# Grader for Homework 3 (`serverless/S3_UPLOAD_ASSIGNMENT.md`)

Static checks on the cloned repository (student code is never executed) and a secret scan of the
git history. No AWS credentials needed, and the app is not fetched (Streamlit Cloud answers every
`*.streamlit.app` URL with the same auth redirect).

```
./grade.py --repo https://github.com/org/repo --app-url https://x.streamlit.app --app-password '...'
./grade.py --batch submissions.csv   # name,repo,app_url,app_password
```

Reports go to `reports/<name>.md` (gitignored). The checks are pattern matches, so each report
ends with a checklist for the live test: log in with the submitted credentials, upload a small
file into the group's bucket, delete it, and look at "Under the hood". Confirm any ❌ and the
"no login" penalty on the live app before taking points off.
