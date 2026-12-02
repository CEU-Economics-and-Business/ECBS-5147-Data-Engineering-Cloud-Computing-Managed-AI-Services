# Serverless: using AWS from Python

Set up your credentials first: [AWS.md](AWS.md).

## Notebooks

| Notebook | Service |
|---|---|
| [1_s3.ipynb](1_s3.ipynb) | S3: buckets and files |
| [2_translate.ipynb](2_translate.ipynb) | Translate |
| [3_web_scraping.ipynb](3_web_scraping.ipynb) | Web scraping (no AWS) |
| [4_comprehend.ipynb](4_comprehend.ipynb) | Comprehend: sentiment, entities, key phrases |
| [5_rekognition.ipynb](5_rekognition.ipynb) | Rekognition: images |
| [bedrock-example.ipynb](bedrock-example.ipynb) | Bedrock: LLMs |

## Streamlit example apps

Minimal Streamlit apps that call AWS with keys from environment variables, behind a login. Use
them as a starting point for the homework, and deploy them to Streamlit Community Cloud.

- [ECBS-5147-DE1-streamlit-s3-list](https://github.com/CEU-Economics-and-Business/ECBS-5147-DE1-streamlit-s3-list): lists your S3 buckets
- [ECBS-5147-DE1-streamlit-s3-upload](https://github.com/CEU-Economics-and-Business/ECBS-5147-DE1-streamlit-s3-upload): uploads a file to a bucket and lists its files

In-class practice: build the upload app yourself, starting from the list app: [S3_UPLOAD_PRACTICE.md](S3_UPLOAD_PRACTICE.md).

## Setting environment variables

macOS / Linux (bash, zsh), for a single command:

```bash
APP_USERNAME=admin APP_PASSWORD=secret uv run streamlit run streamlit_app.py
```

Windows PowerShell (the variables stay set until you close the window):

```powershell
$env:APP_USERNAME = "admin"; $env:APP_PASSWORD = "secret"
uv run streamlit run streamlit_app.py
```

Works everywhere, and the same lines go into *App settings → Secrets* on Streamlit Cloud:

```
AWS_ACCESS_KEY_ID = "..."
AWS_SECRET_ACCESS_KEY = "..."
AWS_DEFAULT_REGION = "eu-west-1"
APP_USERNAME = "..."
APP_PASSWORD = "..."
```

Locally, keep the same lines in a `.env` file (add it to `.gitignore` before your first commit) and
run `uv run --env-file .env streamlit run streamlit_app.py`.

## Homework

[ASSIGNMENT.md](ASSIGNMENT.md)
