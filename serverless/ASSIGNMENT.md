# Homework 4: Research a topic with an AWS-powered analysis app

**Deadline:** Tuesday, 22 December 2026, 23:59 CET<br>
**Weight:** 1.5, one and a half regular homeworks. Together with Homework 3 (weight 0.5), it
weighs as much as two regular homeworks.<br>
**Form Groups of 2** (one group of 3 is OK if the headcount is odd). [Sign up here](https://docs.google.com/spreadsheets/d/1zvGKoXNi3vCgUzMZycDU7LdLgcfcgPtYe3IklaAPAtw/edit?gid=0#gid=0).<br>
**Effort:** 2-3 hours per person.

Come up with a real-world use case / question, build a Streamlit app that answers it using AWS AI services through boto3, deploy
it to Streamlit Community Cloud, run your analysis with it, create charts or tables based on your analysis and write up the results in your README.

You can have Claude, ChatGPT or another AI write all the code. We grade what your app does with AWS and what results you
found.

> [!CAUTION]
> **You lose 50% of your score** if your app works **without logging in**, or if **any key leaks**
> (AWS, Exa, fal.ai, Hugging Face, your `.env`) into your repo, **including git history**,
> your README or a screenshot. If a key leaks, delete it in IAM right away and tell us.

## 1. Use case examples

1. **News across languages:** English, German and Hungarian coverage of the same story. Translate,
   Comprehend (sentiment, entities), Bedrock (summarize the framing).
2. **Speeches vs. statements:** what two politicians say on video and in writing. Transcribe,
   Comprehend (key phrases), Bedrock.
3. **Scanned documents:** annual reports or minutes of two cities or companies. Textract,
   Translate, Bedrock (topics).

## 2. The app

- Calls **at least 3 AWS services** with boto3 (4 for a group of 3; one fewer if you also use a
  third-party API, see below) out of Bedrock
  (`bedrock-runtime`), Comprehend, Translate, Transcribe, Textract, Rekognition, Polly, S3.
  If you want to use another AWS Service, let me know so we can give you access.  
- Has an **"Under the hood" panel** listing every AWS call (service, operation, request ID, latency,
  **estimated cost**) and putting it on the screen.

## 3. Other Assets
You can use a Jupyter notebook or pure Python scripts for creating tables or charts for the assignment. 
You must have 3 charts or tables displayed in your results. Add these notebooks/scripts to the repository, too, and link them from the Readme.

Non-AWS APIs ([Exa](https://exa.ai), [fal.ai](https://fal.ai),
[Hugging Face](https://huggingface.co/docs/huggingface_hub/guides/inference) or others) are fine on their
free tiers, and you can use as many as you like. But **you always need at least 2 AWS services**
(3 for a group of 3), however many third-party APIs you use:

- you don't use a third-party API: at least 3 AWS services (4 for a group of 3)
- you use one or more third-party APIs: at least 2 AWS services (3 for a group of 3)

### AWS rules

- Use this region: `eu-west-1`.
- You have access to these bedrock models: `eu.amazon.nova-micro-v1:0`, `eu.amazon.nova-lite-v1:0` (also reads images and
  PDFs), `mistral.ministral-3-3b-instruct`, `mistral.ministral-3-8b-instruct`. Nothing else is
  enabled.
- Budget: **$5 per group** in total. Long audio, many Textract pages and video cost the most, so
  check the pricing before running a batch.
- Create a **new AWS access key** for the app (IAM → Users → your user → Security credentials) and use it
  only on Streamlit Cloud.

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

The app shows a login form and calls `st.stop()` until the username and password match.

### Setup

Use uv: commit `pyproject.toml` (`requires-python = ">=3.13"`) and `uv.lock`. Put the app in
`streamlit_app.py` at the repo root, and pick Python 3.13 under *Advanced settings* when deploying.

## 3. Results

Run the analysis with the app and commit your findings in the README. Your app must make **at
least 30 successful AWS calls** in total, and **at least 5 to each AWS service** you use. We check this in our AWS logs.

## 4. README

The README is your report. Use these headings: `## Team` (who owns which AWS service), `## App`
(the Streamlit link), `## Problem`, `## Data` (with links), `## Method` (which service does what),
`## Results` (at least 3 charts or tables), `## Conclusion`, and `## Costs`. Don't put the app
password in it.

In `## Costs`, estimate what developing and running this app cost on AWS, including all your trial
and error: one line per service, plus a total, e.g. "Comprehend on ~1,200 words, 10 times: $0.12".
The total must stay under $5.
## Example

In earlier years, student created a blog post with their findings and added the code as part of the post. This year you are required to put your findings in the README; the code will be part of the app you write.
Here is a great example from the past years: https://cosmin-ticu.medium.com/aws-for-political-analysis-2020-romanian-parliamentary-elections-8907f2f52e5a

## Grading (100 points)

Each item is a yes/no check against your repo and our AWS logs.

| ID | Pts | Requirement |
|---|---|---|
| **A** | **11** | **Repository** |
| A1 | 2 | The repo is public |
| A2 | 1 | `streamlit_app.py` at the root |
| A3 | 4 | `pyproject.toml` (Python >=3.13, `streamlit`, `boto3`) and `uv.lock` committed |
| A4 | 2 | `.gitignore` covers `.env` |
| A5 | 2 | `## App` links to a `*.streamlit.app` URL |
| **B** | **9** | **Security** |
| B1 | 5 | Login with the username and password from environment variables, `st.stop()` before anything else |
| B2 | 4 | No keys in the code (no `aws_access_key_id` / `aws_secret_access_key` arguments) |
| **C** | **29** | **AWS through the API** |
| C1 | 8 | At least 3 AWS services, or at least 2 AWS services plus any third-party APIs (one more AWS service for a group of 3) |
| C2 | 3 | Region `eu-west-1`, only the allowed Bedrock models |
| C3 | 5 | `ClientError` is caught and the error code is shown |
| C4 | 8 | "Under the hood" panel with service, operation, request ID and latency for each call |
| C5 | 5 | A cost estimate per call, from a price table in the code |
| **D** | **13** | **AWS usage** |
| D1 | 8 | 30+ successful AWS calls, 5+ per AWS service |
| D2 | 5 | A new access key (created after 1 Dec 2026) was used for AWS AI calls |
| **E** | **38** | **README** |
| E1 | 4 | `## Team`: members and the service each owns |
| E2 | 4 | `## Problem` describes the question |
| E3 | 4 | `## Data` describes the source, with links |
| E4 | 5 | `## Method`: which service does what |
| E5 | 15 | `## Results` has 3+ charts or tables |
| E6 | 3 | `## Conclusion` states what you found |
| E7 | 3 | `## Costs`: the approximate cost of developing the app, per service, total under $5 |

**Deductions:** −50% for a missing login or a leaked key (whole group, applied once). Late
submissions lose 1% per hour.

## Submission (Moodle)

One member submits: everyone's student ID and AWS user name (CEU e-mail), the GitHub repo URL, the
Streamlit app URL, and the app username and password.

Questions: @mention Naida or Zoltan on Teams (we may not answer over the weekend). Courseware: the
notebooks in this folder and [`lecture3_Serverless.md`](../lecture_notes/lecture3_Serverless.md).
