# Homework 3: An AWS-powered analysis app

**Deadline:** Wednesday, 16 December 2026, 23:59 CET<br>
**Groups of 2** (one group of 3 if the headcount is odd). [Sign up here](https://docs.google.com/spreadsheets/d/1zvGKoXNi3vCgUzMZycDU7LdLgcfcgPtYe3IklaAPAtw/edit?gid=0#gid=0).<br>
**Effort:** 2-3 hours per person.

Pick a question, build a Streamlit app that answers it using AWS AI services through boto3, deploy
it to Streamlit Community Cloud, run your analysis with it, and write up the results in your README.

You can have Claude or ChatGPT write all the code. We grade what your app does with AWS and what you
found. After grading, a TA goes through the missing items with your group, so know what your app does.

> [!CAUTION]
> **You lose 50% of your score** if your app works **without logging in**, or if **any key leaks**
> (AWS, Exa, fal.ai, Hugging Face, your `.env`) into your repo, **including git history**,
> your README or a screenshot. If a key leaks, delete it in IAM right away and tell us.

## Warm-up (optional)

- Scrape an English news article and check its sentiment in Python.
- Compare it with a similar article from another site (CNN vs. Fox News).
- Translate a similar non-English article with Amazon Translate and compare the sentiments.
- Download a news video from two YouTube channels as mp3, transcribe them with Amazon Transcribe
  through the API, and compare the sentiments.

## 1. Use case

Your analysis must compare **at least 2 groups** (sources, languages, time periods, ...) with **at
least 5 items each** (articles, documents, audio clips, images, ...). Examples:

1. **News across languages:** English, German and Hungarian coverage of the same story. Translate,
   Comprehend (sentiment, entities), Bedrock (summarize the framing).
2. **Speeches vs. statements:** what two politicians say on video and in writing. Transcribe
   (multi-step), Comprehend (key phrases), Bedrock.
3. **Scanned documents:** annual reports or minutes of two cities or companies. Textract
   (multi-step), Translate, Bedrock (topics).

## 2. The app

- Calls **at least 3 AWS services** with boto3 (4 for a group of 3) out of Bedrock
  (`bedrock-runtime`), Comprehend, Translate, Transcribe, Textract, Rekognition and Polly. S3 doesn't
  count.
- Runs **at least one multi-step job**: start it, poll until it finishes, fetch the result, with
  the data going through S3. For example `start_transcription_job` → `get_transcription_job`, or
  `start_document_text_detection` → `get_document_text_detection`.
- Has an **"Under the hood" panel** listing every AWS call (service, operation, request ID, latency,
  estimated cost).
- Lets you **download** the results and the call log as CSV.

Non-AWS APIs ([Exa](https://exa.ai), [fal.ai](https://fal.ai),
[Hugging Face](https://huggingface.co/docs/huggingface_hub/guides/inference)) are fine on their
free tiers, but don't count towards the 3 services.

### AWS rules

- Region: `eu-west-1`.
- Bedrock models: `eu.amazon.nova-micro-v1:0`, `eu.amazon.nova-lite-v1:0` (also reads images and
  PDFs), `mistral.ministral-3-3b-instruct`, `mistral.ministral-3-8b-instruct`. Nothing else is
  enabled.
- Budget: **$5 per group** in total. Long audio, many Textract pages and video cost the most, so
  check the pricing before running a batch.
- Create a **new access key** for the app (IAM → Users → your user → Security credentials) and use it
  only on Streamlit Cloud. Delete it once you have your grade.

### Secrets and login

Your app reads its secrets from environment variables (`os.environ`), like the
[example apps](README.md#streamlit-example-apps). On Streamlit Cloud, paste them into *App settings →
Secrets*, which turns each line into an environment variable. boto3 picks up the AWS keys by
itself:

```
AWS_ACCESS_KEY_ID = "..."
AWS_SECRET_ACCESS_KEY = "..."
AWS_DEFAULT_REGION = "eu-west-1"
APP_USERNAME = "..."
APP_PASSWORD = "..."
```

Locally, keep the same lines in a `.env` file (add it to `.gitignore` before your first commit) and
run `uv run --env-file .env streamlit run streamlit_app.py`.

The app shows a login form and calls `st.stop()` until the username and password match. Also cap
the number of AWS calls per session in `st.session_state`, so someone who guesses the password
can't burn your budget.

### Setup

Use uv: commit `pyproject.toml` (`requires-python = ">=3.13"`) and `uv.lock`. Put the app in
`streamlit_app.py` at the repo root, and pick Python 3.13 under *Advanced settings* when deploying.

## 3. Results

Run the analysis with the app and commit the exports:

- `results/results.csv`: one row per item, with at least `item_id` and `group`.
- `results/calls.csv`: one row per AWS call, with these columns:
  `timestamp` (ISO 8601, UTC), `service` (e.g. `comprehend`), `operation` (e.g. `detect_sentiment`),
  `request_id` (`response["ResponseMetadata"]["RequestId"]`), `success` (`true`/`false`),
  `latency_ms`, `est_cost_usd`, `job_id` and `job_status` (for multi-step jobs, empty otherwise).

`calls.csv` needs at least 30 successful calls, at least 5 per AWS service, and at least 2 completed
multi-step jobs (a `start_...` and a `get_...` row with the same `job_id` and status `COMPLETED` or
`SUCCEEDED`). We look up the request IDs in CloudTrail, so they must be real.

## 4. README

The README is your report. Use these headings: `## Team` (who owns which AWS service), `## App`
(the Streamlit link), `## Problem`, `## Data` (with links), `## Method` (which service does what),
`## Results` (at least 3 charts or tables), `## Conclusion`, and `## Costs` (per service, with a
total, e.g. "Comprehend on ~1,200 words, 10 times: $0.12"). Don't put the app password in it.

## Grading (100 points)

Each item is a yes/no check against your repo and our AWS logs.

| ID | Pts | Requirement |
|---|---|---|
| **A** | **10** | **Repository** |
| A1 | 2 | The repo is public |
| A2 | 1 | `streamlit_app.py` at the root |
| A3 | 3 | `pyproject.toml` (Python >=3.13, `streamlit`, `boto3`) and `uv.lock` committed |
| A4 | 2 | `.gitignore` covers `.env` |
| A5 | 2 | `## App` links to a `*.streamlit.app` URL |
| **B** | **10** | **Security** |
| B1 | 4 | Login with the username and password from environment variables, `st.stop()` before anything else |
| B2 | 3 | No keys in the code (no `aws_access_key_id` / `aws_secret_access_key` arguments) |
| B3 | 3 | AWS calls per session are capped (`st.session_state`) |
| **C** | **35** | **AWS through the API** |
| C1 | 6 | At least 3 allowed AWS services besides S3 (4 for a group of 3) |
| C2 | 3 | Region `eu-west-1`, only the allowed Bedrock models |
| C3 | 8 | A multi-step job: `start_...`, a polling loop or waiter on `get_...`, the result fetched, S3 in between |
| C4 | 4 | `ClientError` is caught and the error code is shown |
| C5 | 6 | "Under the hood" panel with service, operation, request ID and latency for each call |
| C6 | 4 | A cost estimate per call, from a price table in the code |
| C7 | 2 | Caching (`st.cache_data` / `st.cache_resource`) |
| C8 | 2 | Results and call log downloadable (`st.download_button`) |
| **D** | **20** | **Results** |
| D1 | 4 | `results/results.csv` and `results/calls.csv` with the required columns |
| D2 | 6 | 30+ successful calls, 5+ per service, 2+ completed multi-step jobs |
| D3 | 6 | The request IDs are in CloudTrail under your group's AWS users |
| D4 | 4 | A new access key (created after 1 Dec 2026) was used for AWS AI calls |
| **E** | **25** | **README** |
| E1 | 3 | `## Team`: members and the service each owns |
| E2 | 3 | `## Problem` describes the question |
| E3 | 3 | `## Data` describes the source, with links |
| E4 | 4 | `## Method`: which service does what |
| E5 | 4 | `results.csv` has 2+ groups with 5+ items each |
| E6 | 4 | `## Results` has 3+ charts or tables |
| E7 | 2 | `## Conclusion` states what you found |
| E8 | 2 | `## Costs` per service, total under $5 |

**Deductions:** −50% for a missing login or a leaked key (whole group, applied once). Late
submissions lose 1% per hour.

## Submission (Moodle)

One member submits: everyone's student ID and AWS user name (CEU e-mail), the GitHub repo URL, the
Streamlit app URL, and the app username and password.

Questions: @mention Naida or Zoltan on Teams (we may not answer over the weekend). Courseware: the
notebooks in this folder and [`lecture3_Serverless.md`](../lecture_notes/lecture3_Serverless.md).
