# Homework 3: An AWS-powered analysis app

**Deadline: Wednesday, 16 December 2026, 23:59 (CET)**
**Groups of 2** (a group of 3 only if the class has an odd headcount). [Add your group here](https://docs.google.com/spreadsheets/d/1zvGKoXNi3vCgUzMZycDU7LdLgcfcgPtYe3IklaAPAtw/edit?gid=0#gid=0).
**Expected effort:** 2-3 hours per person, working in parallel.

You will come up with a real-world question, build a Streamlit app that answers it with AWS AI
services called **through the API (boto3)**, deploy the app to Streamlit Community Cloud, run your
analysis with it, and write up the results in your GitHub README.

**AI use policy: go for it.** You can have Claude, ChatGPT, or Copilot write all the code. What we grade
is whether your app really talks to AWS, how it does it, and what you found. After grading, a TA will
spend a few minutes with your group and point out anything from the checklist that is missing, so
make sure you understand what your app does.

> [!CAUTION]
> **You lose 50% of your score** if
> * your Streamlit app can be used **without logging in**, or
> * **any key leaks**: AWS keys, Exa / fal.ai / Hugging Face keys, or your `secrets.toml`, anywhere
>   in your repository, **including git history** (deleting it in a later commit does not help), in
>   your README or in a screenshot.
>
> If a key leaks, delete it immediately (AWS Console → IAM → your user → Security credentials) and
> tell us.

---

## Warm-up exercises (optional)

You don't need to solve these. If you don't have a use case idea yet, they give you a feel for how
long a proper analysis takes.

- Find an article on an English-language news site, scrape it, and check its sentiment using Python.
- Find a comparable article on another English-language news site, scrape it, and compare the
  sentiment. Idea: CNN vs. Fox News.
- Find a comparable article on a non-English site, scrape it, and translate it to English with
  Amazon Translate. Then compare the sentiments.
- Find two comparable news channels on YouTube. Download a news video from both as mp3, use
  Amazon Transcribe **through the API** to convert it to text, and analyze the sentiment.

---

## 1. Pick a use case

A real-world question that involves data analysis and that AWS AI services can help answer. Your
analysis must **compare at least two groups** (sources, languages, time periods, ...) with
**at least 5 items in each group** (articles, documents, audio clips, images, ...).

Example use cases:

1. **News sentiment across languages:** how do English, German, and Hungarian news sites cover the
   same story? Scrape articles, translate them (Translate), score sentiment and entities
   (Comprehend), and summarize the framing (Bedrock).
2. **Political speeches, spoken vs. written:** compare what two politicians say in videos and in their
   written statements. Upload the audio to S3, transcribe it (Transcribe, a multi-step job), then
   compare key phrases (Comprehend) and summarize (Bedrock).
3. **Scanned public documents:** compare annual reports or meeting minutes of two cities or
   companies. Upload the PDFs to S3, extract the text (Textract, a multi-step job), translate them
   where needed (Translate), and classify the topics (Bedrock).

## 2. Build the app

Your app must:

- use **at least 3 different AWS services** through boto3 (4 for a group of 3), out of:
  Bedrock (`bedrock-runtime`), Comprehend, Translate, Transcribe, Textract, Rekognition, Polly.
  S3 doesn't count towards the 3: it's the plumbing, and you'll need it anyway.
- include **at least one multi-step operation**: an asynchronous AWS job that you **start**, **poll**
  until it finishes, then **fetch the result of**, with the data handed over through S3. For example:
  `start_transcription_job` → `get_transcription_job` (Transcribe), `start_document_text_detection` →
  `get_document_text_detection` (Textract), `start_label_detection` → `get_label_detection`
  (Rekognition video), or `start_speech_synthesis_task` → `get_speech_synthesis_task` (Polly).
- show an **"Under the hood" panel** that lists every AWS call the app made (see the call log format
  below).
- **export** the analysis results and the call log as CSV (`st.download_button`).

You may also use non-AWS APIs (for example [Exa](https://exa.ai) for web search, [fal.ai](https://fal.ai), or the
[Hugging Face Inference API](https://huggingface.co/docs/huggingface_hub/guides/inference)) on
their free tiers. They don't count towards the 3 AWS services, and their keys go into secrets, just
like the AWS keys.

### AWS rules

- **Region:** `eu-west-1` for everything.
- **Bedrock models:** only these super-cheap ones are enabled:

  | Model ID | Note |
  |---|---|
  | `eu.amazon.nova-micro-v1:0` | text, cheapest |
  | `eu.amazon.nova-lite-v1:0` | text, images, and PDFs |
  | `mistral.ministral-3-3b-instruct` | text |
  | `mistral.ministral-3-8b-instruct` | text |

- **Budget:** stay under **$5 per group** in total, trial and error included. Long audio (Transcribe),
  many pages (Textract), and video (Rekognition) are where the money goes. Check each service's
  pricing page before you run a batch.
- **A dedicated access key for the app:** in the AWS Console, create a **new access key** for one of
  you (IAM → Users → your user → Security credentials → Create access key) and use it **only** in
  Streamlit Cloud. Keep using your existing key on your laptop. Delete the app key after you get your
  grade.

### Credentials and login

- Locally, put your secrets in `.streamlit/secrets.toml` and **never commit it** (add it to
  `.gitignore` before your first commit). On Streamlit Cloud, paste the same content under
  *App settings → Secrets*.
- Top-level entries in Streamlit secrets also become **environment variables**, and boto3 reads its
  credentials from the environment. So this is all you need, with no keys in your code:

  ```toml
  AWS_ACCESS_KEY_ID = "..."
  AWS_SECRET_ACCESS_KEY = "..."
  AWS_DEFAULT_REGION = "eu-west-1"

  APP_USERNAME = "..."
  APP_PASSWORD = "..."
  ```

- The app must show a **login form first** and call `st.stop()` until the user enters
  `APP_USERNAME` and `APP_PASSWORD` correctly. Nothing else (no AWS call, no data) may be visible
  before logging in.
- Limit the number of AWS calls per session (count them in `st.session_state`), so a stranger who
  guesses your password can't spend your budget.

### Project setup (uv)

- Manage dependencies with **uv**: commit `pyproject.toml` (with `requires-python = ">=3.13"`) and
  `uv.lock`. Streamlit Cloud installs from `uv.lock`.
- The app's entry point is `streamlit_app.py` at the root of the repository.
- When deploying on [share.streamlit.io](https://share.streamlit.io), pick **Python 3.13** under
  *Advanced settings*.

## 3. Run your analysis and commit the results

Run your analysis with the app (locally or on Streamlit Cloud), export the results, and commit them
to a `results/` folder:

- **`results/results.csv`**: one row per analyzed item, with at least the columns `item_id` and
  `group` (the group of your comparison), plus any columns your analysis produces.
- **`results/calls.csv`**: the call log, one row per AWS call, with exactly these columns:

  | Column | Content |
  |---|---|
  | `timestamp` | ISO 8601, UTC |
  | `service` | boto3 service name, e.g. `comprehend`, `bedrock-runtime` |
  | `operation` | boto3 method name, e.g. `detect_sentiment`, `start_transcription_job` |
  | `request_id` | `response["ResponseMetadata"]["RequestId"]` |
  | `success` | `true` / `false` |
  | `latency_ms` | how long the call took |
  | `est_cost_usd` | your cost estimate for this call |
  | `job_id` | the job name/ID for multi-step operations, empty otherwise |
  | `job_status` | the job status returned by the call, empty otherwise |

  It must contain **at least 30 successful AWS calls**, **at least 5 calls to each** of your 3 AWS
  services, and **at least 2 multi-step jobs** that completed (a `start_...` row and a later
  `get_...` row with the same `job_id` and status `COMPLETED` or `SUCCEEDED`). We look up your
  request IDs in AWS CloudTrail, so they must come from real calls made with your group's AWS users.

## 4. Write the README

Your `README.md` is your report. Use **exactly these section headings**:

| Heading | Content |
|---|---|
| `## Team` | Names, and which member owns which AWS service |
| `## App` | Link to your Streamlit Cloud app |
| `## Problem` | What you're researching and why |
| `## Data` | Where the data comes from (with links) |
| `## Method` | What the app does, and which AWS service does what |
| `## Results` | At least **3 charts or tables** made from `results/` (images committed to the repo, or Markdown tables) |
| `## Conclusion` | What you found |
| `## Costs` | Cost breakdown per service, with a total. Approximations are fine, e.g. "Comprehend on ~1,200 words, 10 times: $0.12" |

**Don't put your app password in the README.**

---

## Grading (100 points)

Every item is a yes/no check against your repository and AWS. You get the points if it's there,
and nothing if it isn't.

### A. Repository and setup (10)

| ID | Pts | Requirement |
|---|---|---|
| A1 | 2 | The repository is public |
| A2 | 1 | `streamlit_app.py` is at the repository root |
| A3 | 3 | `pyproject.toml` (with `requires-python = ">=3.13"`, `streamlit` and `boto3`) and `uv.lock` are committed |
| A4 | 2 | `.gitignore` covers `.streamlit/secrets.toml` |
| A5 | 2 | `## App` links to a `*.streamlit.app` URL |

### B. Security (10)

| ID | Pts | Requirement |
|---|---|---|
| B1 | 4 | The app checks a username and password from `st.secrets` and calls `st.stop()` before showing anything else |
| B2 | 3 | No credentials in the code: boto3 clients are created without `aws_access_key_id` / `aws_secret_access_key` arguments |
| B3 | 3 | The number of AWS calls per session is limited (`st.session_state`) |

### C. Using AWS through the API (35)

| ID | Pts | Requirement |
|---|---|---|
| C1 | 6 | At least 3 different allowed AWS services (not counting S3) are called with boto3 (4 for a group of 3) |
| C2 | 3 | The region `eu-west-1` is used, and Bedrock is called only with the allowed model IDs |
| C3 | 8 | At least one multi-step operation in the code: a `start_...` call, a polling loop (or waiter) on the matching `get_...` call, and the result fetched, with S3 in between |
| C4 | 4 | AWS errors are caught (`botocore.exceptions.ClientError`) and the error code is shown to the user |
| C5 | 6 | An "Under the hood" panel lists every AWS call with the service, operation, request ID, and latency |
| C6 | 4 | Each AWS call gets a cost estimate, computed from a price table in the code |
| C7 | 2 | Results or clients are cached (`st.cache_data` / `st.cache_resource`) |
| C8 | 2 | Results and the call log can be downloaded (`st.download_button`) |

### D. Results (20)

| ID | Pts | Requirement |
|---|---|---|
| D1 | 4 | `results/results.csv` and `results/calls.csv` exist with the required columns |
| D2 | 6 | `calls.csv` has at least 30 successful calls, at least 5 per AWS service used, and at least 2 completed multi-step jobs |
| D3 | 6 | The request IDs in `calls.csv` are found in CloudTrail under your group's AWS users |
| D4 | 4 | A dedicated access key was created for the app (after 1 December 2026) and used to call AWS AI services |

### E. README report (25)

| ID | Pts | Requirement |
|---|---|---|
| E1 | 3 | `## Team` names the members and which AWS service each owns |
| E2 | 3 | `## Problem` describes the question |
| E3 | 3 | `## Data` describes the data source, with links |
| E4 | 4 | `## Method` explains which AWS service does what |
| E5 | 4 | `results/results.csv` compares at least 2 groups with at least 5 items each |
| E6 | 4 | `## Results` has at least 3 charts or tables |
| E7 | 2 | `## Conclusion` states what you found |
| E8 | 2 | `## Costs` breaks down the costs per service, with a total under $5 |

### Deductions

- **−50%** of the total for a missing login or a leaked key (see the box at the top). It applies to the
  whole group, once.
- **Late submission:** 1% of the points is deducted for every hour between the deadline and your
  submission.

---

## Submission (Moodle)

One member submits for the group:

1. Student IDs of all members
2. AWS user names (your CEU e-mail addresses) of all members
3. GitHub repository URL (public)
4. Streamlit Cloud app URL
5. App username and password

## Getting help

@mention Naida or Zoltan on Teams. *We can't guarantee that we can help over the weekend.*

Courseware: the notebooks in [`serverless/`](.) and [`lecture_notes/lecture3_Serverless.md`](../lecture_notes/lecture3_Serverless.md).
