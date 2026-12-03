#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""
Grade Homework 3 (serverless/S3_UPLOAD_ASSIGNMENT.md) from the repository.

Student code is never executed: the repository is cloned and analysed as text. Streamlit Cloud
answers every *.streamlit.app URL with the same auth redirect, so the app itself is not fetched;
the report ends with a checklist for the live test
(log in, upload, delete), which a TA does by hand.

    ./grade.py --repo https://github.com/org/repo --app-url https://x.streamlit.app [--app-password PW] [--name group1]

    ./grade.py --batch submissions.csv
        # columns: name,repo,app_url,app_password

Reports are written to reports/<name>.md (gitignored). Every check is a pattern match on the
code, so the TA confirms failures on the live app before taking points off.
"""

import argparse
import csv
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

REPORTS_DIR = Path(__file__).parent / "reports"

SECRET_PATTERNS = [
    ("AWS access key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("AWS secret access key", re.compile(r"(?i)aws_?secret_?access_?key\W{0,5}[\"']?([A-Za-z0-9/+]{40})\b")),
]
PLACEHOLDER_RE = re.compile(r"(?i)example|\.\.\.|xxx|your|<|placeholder|changeme|dummy|test")
SECRET_FILES = re.compile(r"(^|/)(\.streamlit/secrets\.toml|\.env|[^/]*accessKeys\.csv|[^/]*credentials(\.csv)?|[^/]*\.pem)$")

LIVE_CHECKLIST = [
    "The app URL opens and shows a login form; nothing else is visible before logging in",
    "Log in with the submitted username and password",
    "The bucket dropdown lists buckets; pick the group's bucket",
    "Upload a small file: a success message appears",
    "The file shows up in the table with its size and last modified time",
    "Delete the file: it disappears from the table",
    "\"Under the hood\" has `put_object`, `list_objects_v2` and `delete_object` rows with request ID, latency and cost",
]


@dataclass
class Item:
    points: int
    title: str
    passed: bool = False
    note: str = ""


@dataclass
class Report:
    name: str
    repo: str
    app_url: str
    items: list[Item] = field(default_factory=list)
    penalties: list[str] = field(default_factory=list)

    def add(self, points, title, passed, note=""):
        self.items.append(Item(points, title, bool(passed), note))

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


def read_code(repo_dir):
    files = [p for p in repo_dir.rglob("*.py") if not any(part.startswith(".") or part in {"venv", "site-packages"} for part in p.relative_to(repo_dir).parts)]
    return "\n".join(p.read_text(errors="replace") for p in files)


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


def has(code, *patterns):
    return all(re.search(p, code) for p in patterns)


def grade(name, repo_url, app_url, app_password=None):
    rep = Report(name, repo_url, app_url)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        try:
            clone(repo_url, repo)
        except subprocess.CalledProcessError as e:
            rep.penalties.append(f"repository could not be cloned: {e.stderr.strip()[:200]}")
            return rep

        leaks = scan_secrets(repo, app_password)
        if leaks:
            rep.penalties.append("**Key leak:** " + "; ".join(leaks))
        code = read_code(repo)

    login = has(code, r"os\.(environ|getenv)", r"APP_PASSWORD", r"st\.stop\(\)", r"type\s*=\s*[\"']password[\"']")
    if not login:
        rep.penalties.append("**No login gate found in the code** (TA: confirm on the live app before applying)")

    streamlit_url = re.fullmatch(r"https://[\w.-]+\.streamlit\.app/?", app_url or "")
    rep.add(2, "The app runs on a `*.streamlit.app` URL and asks for a login", streamlit_url and login,
            ("" if streamlit_url else "not a *.streamlit.app URL; ") + f"login in code: {'yes' if login else 'no'}")
    rep.add(2, "Upload with `put_object` and a success message",
            has(code, r"st\.file_uploader", r"\.put_object\(", r"st\.success\("))
    rep.add(1, "File table with size and last modified",
            has(code, r"\.list_objects_v2\(", r"[\"']Size[\"']", r"[\"']LastModified[\"']", r"st\.(dataframe|table|data_editor)\("))
    rep.add(1, "Delete with `delete_object`", has(code, r"\.delete_objects?\(", r"st\.button\("))
    rep.add(1, "Bucket dropdown", has(code, r"st\.(selectbox|radio)\(", r"\.list_buckets\("))
    rep.add(1, "AWS errors caught and shown with `st.error()`",
            has(code, r"except\s*\(?[^:]*(ClientError|BotoCoreError)", r"st\.error\("))
    prices = re.search(r"(?is)PRICES?\s*=\s*\{(.*?)\}", code)
    priced = [op for op in ["put_object", "list_objects_v2", "delete_object"] if prices and op in prices[1]]
    rep.add(2, "\"Under the hood\" with request ID, latency and cost for `put_object`, `list_objects_v2`, `delete_object`",
            has(code, r"(?i)under[ _-]the[ _-]hood", r"RequestId", r"perf_counter|monotonic|time\.time\(") and len(priced) == 3,
            f"priced: {', '.join(priced) or 'none'}")
    return rep


def render(rep):
    raw = sum(i.points for i in rep.items if i.passed)
    lines = [f"# {rep.name}", "", f"Repository: {rep.repo}  ", f"App: {rep.app_url}", ""]
    if rep.penalties:
        lines += ["## ⚠️ 50% deduction", ""] + [f"- {p}" for p in rep.penalties] + [""]
    lines += [f"**Score from the code: {rep.score:g} / 10**" + (f" (raw {raw}, halved)" if rep.penalties else ""), "",
              "| | Pts | Check | Note |", "|---|---|---|---|"]
    for i in rep.items:
        note = i.note.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {'✅' if i.passed else '❌'} | {i.points if i.passed else 0}/{i.points} | {i.title} | {note} |")
    lines += ["", "## Live test (TA)", ""] + [f"- [ ] {c}" for c in LIVE_CHECKLIST]
    lines += ["", "Late submission deduction (1%/hour) is applied in Moodle, not here."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    ap.add_argument("--app-url")
    ap.add_argument("--app-password")
    ap.add_argument("--name")
    ap.add_argument("--batch", type=Path)
    args = ap.parse_args()

    if args.batch:
        jobs = [(r["name"], r["repo"], r["app_url"], r.get("app_password")) for r in csv.DictReader(args.batch.open())]
    elif args.repo and args.app_url:
        name = args.name or re.sub(r"\W+", "-", args.repo.rstrip("/").split("/")[-1])
        jobs = [(name, args.repo, args.app_url, args.app_password)]
    else:
        ap.error("give --repo and --app-url, or --batch")

    REPORTS_DIR.mkdir(exist_ok=True)
    for name, repo, app_url, pw in jobs:
        rep = grade(name, repo, app_url, pw)
        out = REPORTS_DIR / f"{name}.md"
        out.write_text(render(rep))
        print(f"{rep.score:5g}  {name}  {'PENALTY ' if rep.penalties else ''}→ {out}")


if __name__ == "__main__":
    sys.exit(main())
