#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.13"
# dependencies = ["boto3"]
# ///
"""
Grade Homework 3 (serverless/ASSIGNMENT.md) by reading the repository and AWS, never the UI.

Student code is never executed: the repository is cloned and analysed as text. AWS checks
(CloudTrail request IDs, the dedicated app key) use the admin profile.

    AWS_PROFILE=ceu ./grade.py --repo https://github.com/org/repo \
        --aws-user a@student.ceu.edu --aws-user b@student.ceu.edu [--app-password PW] [--name group1]

    AWS_PROFILE=ceu ./grade.py --batch submissions.csv
        # columns: name,repo,aws_users,app_password   (aws_users separated by ';')

Reports are written to reports/<name>.md (gitignored). Items marked "heuristic" are pattern
matches on the code; the TA confirms them when they meet the group.
"""

import argparse
import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import boto3

HOMEWORK_START = datetime(2026, 12, 1, tzinfo=timezone.utc)
REGION = "eu-west-1"
REPORTS_DIR = Path(__file__).parent / "reports"

AI_SERVICES = {"bedrock-runtime", "comprehend", "translate", "transcribe", "textract", "rekognition", "polly"}
# Service names as they appear in get_access_key_last_used / CloudTrail
AI_SERVICES_IAM = {"bedrock", "comprehend", "translate", "transcribe", "textract", "rekognition", "polly"}
ALLOWED_MODELS = {
    "eu.amazon.nova-micro-v1:0",
    "eu.amazon.nova-lite-v1:0",
    "amazon.nova-micro-v1:0",
    "amazon.nova-lite-v1:0",
    "mistral.ministral-3-3b-instruct",
    "mistral.ministral-3-8b-instruct",
}
MODEL_ID_RE = re.compile(
    r"""["']((?:eu\.|us\.|global\.|apac\.)?(?:amazon|anthropic|mistral|meta|cohere|ai21|deepseek|qwen|openai|google|nvidia|writer|zai)\.[\w.:-]+)["']"""
)
REGION_RE = re.compile(r"""["']((?:us|eu|ap|ca|sa|me|af|il|mx)-(?:north|south|east|west|central|northeast|southeast|northwest|southwest)-\d)["']""")
CLIENT_RE = re.compile(r"""\.client\(\s*(?:service_name\s*=\s*)?["']([a-z0-9-]+)["']""")
MULTI_STEP = {
    "start_transcription_job": "get_transcription_job",
    "start_document_text_detection": "get_document_text_detection",
    "start_document_analysis": "get_document_analysis",
    "start_expense_analysis": "get_expense_analysis",
    "start_lending_analysis": "get_lending_analysis",
    "start_label_detection": "get_label_detection",
    "start_face_detection": "get_face_detection",
    "start_text_detection": "get_text_detection",
    "start_content_moderation": "get_content_moderation",
    "start_celebrity_recognition": "get_celebrity_recognition",
    "start_segment_detection": "get_segment_detection",
    "start_person_tracking": "get_person_tracking",
    "start_speech_synthesis_task": "get_speech_synthesis_task",
    "start_sentiment_detection_job": "describe_sentiment_detection_job",
    "start_entities_detection_job": "describe_entities_detection_job",
    "start_key_phrases_detection_job": "describe_key_phrases_detection_job",
    "start_text_translation_job": "describe_text_translation_job",
}
DONE_STATUSES = {"COMPLETED", "SUCCEEDED"}
CALLS_COLUMNS = ["timestamp", "service", "operation", "request_id", "success", "latency_ms", "est_cost_usd", "job_id", "job_status"]
README_SECTIONS = ["Team", "App", "Problem", "Data", "Method", "Results", "Conclusion", "Costs"]
SERVICE_WORDS = re.compile(r"bedrock|comprehend|translate|transcribe|textract|rekognition|polly", re.I)

SECRET_PATTERNS = [
    ("AWS access key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("AWS secret access key", re.compile(r"(?i)aws_?secret_?access_?key\W{0,5}[\"']?([A-Za-z0-9/+]{40})\b")),
    ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("API key assignment", re.compile(r"(?i)(?:exa|fal|hf|huggingface|openai|anthropic)_?(?:api)?_?(?:key|token)\s*[=:]\s*[\"']([^\"'\s]{16,})[\"']")),
]
PLACEHOLDER_RE = re.compile(r"(?i)example|\.\.\.|xxx|your|<|placeholder|changeme|dummy|test")
SECRET_FILES = re.compile(r"(^|/)(\.streamlit/secrets\.toml|\.env|[^/]*accessKeys\.csv|[^/]*credentials(\.csv)?|[^/]*\.pem)$")


@dataclass
class Item:
    id: str
    points: int
    title: str
    passed: bool = False
    note: str = ""
    heuristic: bool = False


@dataclass
class Report:
    name: str
    repo: str
    items: list[Item] = field(default_factory=list)
    penalties: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def add(self, id, points, title, passed, note="", heuristic=False):
        self.items.append(Item(id, points, title, bool(passed), note, heuristic))

    @property
    def score(self):
        raw = sum(i.points for i in self.items if i.passed)
        return raw * 0.5 if self.penalties else raw


def git(repo_dir, *args):
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True, check=True).stdout


def clone(url, dest):
    env = {"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
    subprocess.run(
        ["git", "-c", "credential.helper=", "clone", "--quiet", "--no-checkout", url, str(dest)],
        check=True, capture_output=True, text=True, env=env,
    )
    git(dest, "checkout", "--quiet", "HEAD")


def github_is_public(url):
    m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+?)(?:\.git)?/?$", url)
    if not m:
        return None
    try:
        with urllib.request.urlopen(f"https://api.github.com/repos/{m[1]}/{m[2]}", timeout=15) as r:
            return not json.load(r).get("private", True)
    except urllib.error.HTTPError:
        return False


def read_code(repo_dir):
    files = [p for p in repo_dir.rglob("*.py") if not any(part.startswith(".") or part in {"venv", "site-packages"} for part in p.relative_to(repo_dir).parts)]
    return {str(p.relative_to(repo_dir)): p.read_text(errors="replace") for p in files}


def readme_sections(text):
    sections, current = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            current = m[1].strip()
            sections[current] = ""
        elif current:
            sections[current] += line + "\n"
    return sections


def words(text):
    return len(re.findall(r"\w+", text))


def read_csv(path):
    if not path.exists():
        return None, []
    rows = list(csv.DictReader(io.StringIO(path.read_text(errors="replace"))))
    header = list(rows[0].keys()) if rows else next(csv.reader([path.read_text(errors="replace").splitlines()[0]]), [])
    return [h.strip() for h in header], rows


def truthy(v):
    return str(v).strip().lower() in {"true", "1", "yes", "y"}


def scan_secrets(repo_dir, app_password):
    findings = []
    for path in set(git(repo_dir, "log", "--all", "--name-only", "--format=").split()):
        if SECRET_FILES.search(path):
            findings.append(f"secret file committed: `{path}`")
    added = [l[1:] for l in git(repo_dir, "log", "--all", "-p", "--no-color", "--format=").splitlines() if l.startswith("+") and not l.startswith("+++")]
    for line in added:
        for label, rx in SECRET_PATTERNS:
            for m in rx.finditer(line):
                value = m.group(m.lastindex or 0)
                if not PLACEHOLDER_RE.search(value):
                    findings.append(f"{label} in git history: `{value[:8]}…`")
        if app_password and len(app_password) >= 4 and app_password in line:
            findings.append("app password in git history")
    return sorted(set(findings))


def cloudtrail_events(users):
    """All CloudTrail management events of the given users since the homework started."""
    ct = boto3.client("cloudtrail", region_name=REGION)
    events = []
    for user in users:
        pages = ct.get_paginator("lookup_events").paginate(
            LookupAttributes=[{"AttributeKey": "Username", "AttributeValue": user}],
            StartTime=HOMEWORK_START,
        )
        for page in pages:
            events += [json.loads(e["CloudTrailEvent"]) for e in page["Events"]]
    return events


def app_key_used(users):
    """(passed, note): a key created after HOMEWORK_START that was last used for an AI service."""
    iam = boto3.client("iam")
    notes = []
    for user in users:
        try:
            keys = iam.list_access_keys(UserName=user)["AccessKeyMetadata"]
        except iam.exceptions.NoSuchEntityException:
            notes.append(f"{user}: no such IAM user")
            continue
        for k in keys:
            last = iam.get_access_key_last_used(AccessKeyId=k["AccessKeyId"])["AccessKeyLastUsed"]
            svc = last.get("ServiceName", "N/A")
            notes.append(f"{user}: …{k['AccessKeyId'][-4:]} created {k['CreateDate']:%Y-%m-%d}, last used for {svc}")
            if k["CreateDate"] >= HOMEWORK_START and svc in AI_SERVICES_IAM:
                return True, "; ".join(notes)
    return False, "; ".join(notes) or "no access keys"


def grade(name, repo_url, users, app_password=None):
    rep = Report(name, repo_url)
    n_services = 4 if len(users) >= 3 else 3
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        try:
            clone(repo_url, repo)
        except subprocess.CalledProcessError as e:
            rep.penalties.append(f"repository could not be cloned: {e.stderr.strip()[:200]}")
            return rep

        # --- Penalties -------------------------------------------------------------------
        leaks = scan_secrets(repo, app_password)
        if leaks:
            rep.penalties.append("**Key leak:** " + "; ".join(leaks))

        code = read_code(repo)
        all_code = "\n".join(code.values())
        app = (repo / "streamlit_app.py").read_text(errors="replace") if (repo / "streamlit_app.py").exists() else ""
        readme_path = next((p for p in repo.iterdir() if p.name.lower() == "readme.md"), None)
        readme = readme_path.read_text(errors="replace") if readme_path else ""
        sections = readme_sections(readme)

        # --- A. Repository and setup -----------------------------------------------------
        public = github_is_public(repo_url)
        rep.add("A1", 2, "Repository is public", public, "not a github.com URL" if public is None else "")
        rep.add("A2", 1, "`streamlit_app.py` at the root", bool(app))
        a3_note, a3 = [], False
        if (repo / "pyproject.toml").exists():
            try:
                pp = tomllib.loads((repo / "pyproject.toml").read_text())["project"]
                rp = pp.get("requires-python", "")
                deps = " ".join(pp.get("dependencies", [])).lower()
                py_ok = bool(re.search(r"3\.13", rp))
                a3 = py_ok and "streamlit" in deps and "boto3" in deps and (repo / "uv.lock").exists()
                a3_note.append(f"requires-python={rp!r}, uv.lock={'yes' if (repo / 'uv.lock').exists() else 'no'}")
            except (tomllib.TOMLDecodeError, KeyError) as e:
                a3_note.append(f"unreadable pyproject.toml: {e}")
        else:
            a3_note.append("no pyproject.toml")
        rep.add("A3", 3, "`pyproject.toml` (Python 3.13, streamlit, boto3) and `uv.lock`", a3, "; ".join(a3_note))
        gi = (repo / ".gitignore").read_text(errors="replace") if (repo / ".gitignore").exists() else ""
        rep.add("A4", 2, "`.gitignore` covers `.streamlit/secrets.toml`", re.search(r"(?m)^\s*/?(\.streamlit/?(secrets\.toml)?|secrets\.toml|\*\.toml)\s*$", gi))
        app_url = re.search(r"https://[\w.-]+\.streamlit\.app\S*", sections.get("App", ""))
        rep.add("A5", 2, "`## App` links to a `*.streamlit.app` URL", app_url, app_url[0] if app_url else "")

        # --- B. Security -----------------------------------------------------------------
        b1 = all(re.search(p, all_code) for p in [r"st\.secrets", r"st\.stop\(\)", r"type\s*=\s*[\"']password[\"']"])
        rep.add("B1", 4, "Login from `st.secrets` + `st.stop()`", b1, "TA: confirm the live app asks for a login", heuristic=True)
        if not b1:
            rep.penalties.append("**No login gate found in the code** (TA: confirm on the live app before applying)")
        explicit_keys = re.search(r"aws_(access_key_id|secret_access_key)\s*=", all_code)
        rep.add("B2", 3, "No credentials passed to boto3", not explicit_keys, explicit_keys[0] if explicit_keys else "")
        b3 = "session_state" in all_code and re.search(r"(?i)(max|limit)\w*_?calls|calls\w*_?(max|limit)|call_?limit|max_?api", all_code)
        rep.add("B3", 3, "AWS calls per session are limited", b3, heuristic=True)

        # --- C. Using AWS through the API ------------------------------------------------
        # Clients are often created through a helper (get_client("comprehend")), so also count quoted service names.
        clients = set(CLIENT_RE.findall(all_code)) | {s for s in AI_SERVICES | {"s3"} if re.search(rf"[\"']{s}[\"']", all_code)}
        ai_clients = clients & AI_SERVICES
        rep.add("C1", 6, f"At least {n_services} allowed AWS services besides S3", len(ai_clients) >= n_services, ", ".join(sorted(clients)) or "no boto3 clients")
        other_regions = set(REGION_RE.findall(all_code)) - {REGION}
        bad_models = {m for m in MODEL_ID_RE.findall(all_code) if m not in ALLOWED_MODELS}
        rep.add("C2", 3, "`eu-west-1` only, allowed Bedrock models only", not other_regions and not bad_models,
                "; ".join(filter(None, [f"other regions: {sorted(other_regions)}" if other_regions else "", f"models: {sorted(bad_models)}" if bad_models else ""])))
        pairs = [(s, g) for s, g in MULTI_STEP.items() if re.search(rf"\.{s}\(", all_code) and re.search(rf"\.{g}\(|get_waiter\(", all_code)]
        polls = re.search(r"\bwhile\b|get_waiter\(", all_code)
        s3_handoff = "s3" in clients and re.search(r"\.(upload_file|upload_fileobj|put_object)\(", all_code)
        rep.add("C3", 8, "Multi-step operation (start → poll → result, via S3)", pairs and polls and s3_handoff,
                f"pairs: {[s for s, _ in pairs]}, polling: {bool(polls)}, S3 upload: {bool(s3_handoff)}")
        rep.add("C4", 4, "`ClientError` caught and the error code shown",
                re.search(r"except\s*\(?[^:]*ClientError", all_code) and re.search(r"\[[\"']Error[\"']\]\s*\[[\"']Code[\"']\]|\.get\([\"']Error[\"']", all_code))
        c5 = re.search(r"(?i)under[ _-]the[ _-]hood", all_code) and re.search(r"RequestId", all_code) and re.search(r"perf_counter|monotonic|time\.time\(", all_code)
        rep.add("C5", 6, "\"Under the hood\" panel with request ID and latency", c5, heuristic=True)
        c6 = re.search(r"(?i)(price|pricing)\w*\s*=\s*\{", all_code) and re.search(r"(?i)est\w*_cost|cost_usd", all_code)
        rep.add("C6", 4, "Per-call cost estimate from a price table", c6, heuristic=True)
        rep.add("C7", 2, "Caching (`st.cache_data` / `st.cache_resource`)", re.search(r"st\.cache_(data|resource)", all_code))
        rep.add("C8", 2, "`st.download_button`", re.search(r"st\.download_button\(", all_code))

        # --- D. Results ------------------------------------------------------------------
        res_header, res_rows = read_csv(repo / "results" / "results.csv")
        calls_header, calls = read_csv(repo / "results" / "calls.csv")
        d1_missing = ([] if res_header and {"item_id", "group"} <= set(res_header) else ["results.csv: item_id/group"]) + \
                     ([] if calls_header and set(CALLS_COLUMNS) <= set(calls_header) else [f"calls.csv: {sorted(set(CALLS_COLUMNS) - set(calls_header or []))}"])
        rep.add("D1", 4, "`results/results.csv` and `results/calls.csv` with required columns", not d1_missing, "; ".join(d1_missing))

        ok_calls = [c for c in calls if truthy(c.get("success"))]
        per_service = {}
        for c in ok_calls:
            per_service[c.get("service", "").strip()] = per_service.get(c.get("service", "").strip(), 0) + 1
        ai_counts = {s: n for s, n in per_service.items() if s in AI_SERVICES}
        services_5 = [s for s, n in ai_counts.items() if n >= 5]
        started = {c.get("job_id") for c in ok_calls if c.get("operation", "").startswith("start_") and c.get("job_id")}
        completed = {c.get("job_id") for c in ok_calls if c.get("job_id") in started and not c.get("operation", "").startswith("start_")
                     and c.get("job_status", "").strip().upper() in DONE_STATUSES}
        d2 = len(ok_calls) >= 30 and len(services_5) >= n_services and len(completed) >= 2
        rep.add("D2", 6, f"≥30 successful calls, ≥5 each for {n_services} services, ≥2 completed jobs", d2,
                f"{len(ok_calls)} successful; per service {dict(sorted(per_service.items()))}; completed jobs {len(completed)}")

        # CloudTrail: S3 object calls are data events and are not in the event history.
        try:
            events = cloudtrail_events(users)
            trail_ids = {e.get("requestID") for e in events}
            to_check = {c["request_id"].strip() for c in ok_calls if c.get("service", "").strip() in AI_SERVICES and c.get("request_id", "").strip()}
            found = to_check & trail_ids
            ratio = len(found) / len(to_check) if to_check else 0
            rep.add("D3", 6, "Request IDs found in CloudTrail under the group's users", to_check and ratio >= 0.9,
                    f"{len(found)}/{len(to_check)} AI-service request IDs found ({ratio:.0%}); {len(events)} events for the group since {HOMEWORK_START:%Y-%m-%d}")
            d4, d4_note = app_key_used(users)
            rep.add("D4", 4, "Dedicated app key created after 1 Dec and used for AI services", d4, d4_note)
            spend_note = ", ".join(f"{k}: {v}" for k, v in sorted(_count(e.get("eventSource", "").split(".")[0] for e in events).items()))
            rep.warnings.append(f"CloudTrail calls by source: {spend_note or 'none'}")
        except Exception as e:  # missing credentials, throttling, ...
            rep.add("D3", 6, "Request IDs found in CloudTrail", False, f"AWS check failed: {e}")
            rep.add("D4", 4, "Dedicated app key", False, f"AWS check failed: {e}")

        # --- E. README report ------------------------------------------------------------
        missing = [s for s in README_SECTIONS if s not in sections]
        if missing:
            rep.warnings.append(f"README sections missing or misspelled: {missing}; found {list(sections)}")
        team = sections.get("Team", "")
        rep.add("E1", 3, "`## Team`: members and the service each owns", words(team) >= 5 and SERVICE_WORDS.search(team))
        rep.add("E2", 3, "`## Problem`", words(sections.get("Problem", "")) >= 30, f"{words(sections.get('Problem', ''))} words")
        data = sections.get("Data", "")
        rep.add("E3", 3, "`## Data` with links", words(data) >= 8 and re.search(r"https?://", data))
        method = sections.get("Method", "")
        rep.add("E4", 4, "`## Method`: which service does what", words(method) >= 50 and len(set(m.lower() for m in SERVICE_WORDS.findall(method))) >= min(n_services, 3),
                f"services named: {sorted(set(m.lower() for m in SERVICE_WORDS.findall(method)))}")
        groups = _count(r.get("group", "").strip() for r in res_rows if r.get("group", "").strip())
        rep.add("E5", 4, "≥2 groups with ≥5 items each in `results.csv`", sum(1 for n in groups.values() if n >= 5) >= 2, str(dict(groups)))
        results = sections.get("Results", "")
        images = [p for p in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", results) + re.findall(r"<img[^>]+src=[\"']([^\"']+)", results)
                  if p.startswith("http") or (readme_path.parent / p).exists()]
        tables = len(re.findall(r"(?m)^\s*\|?\s*:?-{3,}:?\s*\|", results))
        rep.add("E6", 4, "`## Results`: ≥3 charts or tables", len(images) + tables >= 3, f"{len(images)} images, {tables} tables")
        rep.add("E7", 2, "`## Conclusion`", words(sections.get("Conclusion", "")) >= 30, f"{words(sections.get('Conclusion', ''))} words")
        costs = sections.get("Costs", "")
        totals = [float(x) for x in re.findall(r"(?i)total[^\n$]*\$\s*([\d.]+)", costs)]
        rep.add("E8", 2, "`## Costs` per service, total under $5", totals and totals[-1] < 5 and len(re.findall(r"\$\s*[\d.]+", costs)) >= 2,
                f"total: ${totals[-1]}" if totals else "no 'total … $x' found")
    return rep


def _count(it):
    out = {}
    for x in it:
        out[x] = out.get(x, 0) + 1
    return out


def render(rep):
    raw = sum(i.points for i in rep.items if i.passed)
    lines = [f"# {rep.name}", "", f"Repository: {rep.repo}", ""]
    if rep.penalties:
        lines += ["## ⚠️ 50% deduction", ""] + [f"- {p}" for p in rep.penalties] + [""]
    lines += [f"**Score: {rep.score:g} / 100**" + (f" (raw {raw}, halved)" if rep.penalties else ""), "",
              "| | ID | Pts | Requirement | Note |", "|---|---|---|---|---|"]
    for i in rep.items:
        mark = "✅" if i.passed else "❌"
        note = (i.note + (" *(heuristic)*" if i.heuristic else "")).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {mark} | {i.id} | {i.points if i.passed else 0}/{i.points} | {i.title} | {note} |")
    if rep.warnings:
        lines += ["", "## Notes", ""] + [f"- {w}" for w in rep.warnings]
    lines += ["", "Late submission deduction (1%/hour) is applied in Moodle, not here."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    ap.add_argument("--aws-user", action="append", default=[])
    ap.add_argument("--app-password")
    ap.add_argument("--name")
    ap.add_argument("--batch", type=Path)
    args = ap.parse_args()

    if args.batch:
        jobs = [(r["name"], r["repo"], [u.strip().lower() for u in r["aws_users"].split(";") if u.strip()], r.get("app_password"))
                for r in csv.DictReader(args.batch.open())]
    elif args.repo and args.aws_user:
        name = args.name or re.sub(r"\W+", "-", args.repo.rstrip("/").split("/")[-1])
        jobs = [(name, args.repo, [u.lower() for u in args.aws_user], args.app_password)]
    else:
        ap.error("give --repo and --aws-user, or --batch")

    REPORTS_DIR.mkdir(exist_ok=True)
    for name, repo, users, pw in jobs:
        rep = grade(name, repo, users, pw)
        out = REPORTS_DIR / f"{name}.md"
        out.write_text(render(rep))
        print(f"{rep.score:5g}  {name}  {'PENALTY ' if rep.penalties else ''}→ {out}")


if __name__ == "__main__":
    sys.exit(main())
