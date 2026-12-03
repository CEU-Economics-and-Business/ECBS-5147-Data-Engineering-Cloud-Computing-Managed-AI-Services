# Homework 3: S3 upload app on Streamlit Cloud

**Deadline:** Tuesday, 8 December 2026, 23:59 CET<br>
**Weight:** 0.5, half of a regular homework. Homework 4 (the analysis app) counts 1.5, so the two
together weigh as much as two regular homeworks.<br>
**Groups of 2** (one group of 3 is OK if the headcount is odd), the same pairs as in the
[group sign-up sheet](https://docs.google.com/spreadsheets/d/1zvGKoXNi3vCgUzMZycDU7LdLgcfcgPtYe3IklaAPAtw/edit?gid=0#gid=0).<br>

You've seen [ECBS-5147-DE1-streamlit-s3-list](https://github.com/CEU-Economics-and-Business/ECBS-5147-DE1-streamlit-s3-list),
which lists your S3 buckets behind a login. Extend it into an app that uploads a file to a bucket,
shows what's in it and deletes files, then deploy it to Streamlit Community Cloud. You can use AI to
write the code, but make sure you understand it.

> [!CAUTION]
> Do not publish an app without login, and do not leak **any key**
> (AWS keys, your `.env`) into your repo, **including git history**. If a key leaks, delete the repository
> right away and tell us.

## Setup

1. Pick a bucket for your group in `eu-west-1`: reuse one that a group member already created, or
   create a new one (S3 console, or `aws s3 mb s3://<your-names>-upload`). Everyone can write to
   every bucket in our account, so **only upload into your own**.
2. Copy `streamlit_app.py`, `pyproject.toml`, `.gitignore` and your `.env` from the s3-list example
   into a new folder, and run it once:

   ```
   uv run --env-file .env streamlit run streamlit_app.py
   ```

## What to build

Keep the login, the environment variable check and the "Under the hood" panel from the s3-list
app. Log every new AWS call with `add_under_the_hood()`, the same way `list_buckets` is logged.

1. **Pick a bucket.** Replace the bucket table with a dropdown of the bucket names
   (`st.selectbox`).
2. **Upload a file.** Add a file picker (`st.file_uploader`) and an *Upload* button (`st.button`).
   When both are there, upload the file with `s3.put_object(Bucket=..., Key=..., Body=...)`, using
   the file's name as the key, and show a success message (`st.success`).
3. **List the files.** Under the upload, show the files in the selected bucket as a table: name,
   size in bytes, last modified. Use `s3.list_objects_v2(Bucket=...)`; the files are in
   `response["Contents"]`. Careful: an empty bucket has no `"Contents"` key at all. Show
   `st.info("This bucket is empty.")` instead.
4. **Delete a file.** Add a *Delete* button for a selected file that calls
   `s3.delete_object(Bucket=..., Key=...)`.
5. **Errors.** Wrap the AWS calls in `try` / `except (ClientError, BotoCoreError)` and show the
   error with `st.error()` instead of a stack trace. Try it: change a character of
   `AWS_SECRET_ACCESS_KEY` in your `.env` and restart the app.
6. **Costs.** Add `put_object`, `list_objects_v2` and `delete_object` to the `PRICES` table. Look up
   the price of PUT, LIST and DELETE requests for S3 Standard in eu-west-1 on the
   [S3 pricing page](https://aws.amazon.com/s3/pricing/).

### Check yourself

- Upload a file, and it shows up in the table without reloading the page.
- Delete it, and it disappears from the table.
- The "Under the hood" panel shows `put_object`, `list_objects_v2` and `delete_object` rows with a
  request ID, the latency and a cost.

## Deploy

Push the code to a **public GitHub repo**: `streamlit_app.py`, `pyproject.toml`, `uv.lock`,
`.gitignore` (covering `.env`). Then deploy it to Streamlit Community Cloud: pick Python 3.13 under
*Advanced settings* and paste the contents of your `.env` into *App settings → Secrets*.

## Grading (10 points)

We log in to your app, upload a file, delete it and look at your repo.

| Pts | Check |
|---|---|
| 2 | The app runs on a `*.streamlit.app` URL and asks for a login |
| 2 | Uploading a file works and shows a success message |
| 1 | The file table lists the uploaded file with its size and last modified time |
| 1 | Deleting a file works and it disappears from the table |
| 1 | Bucket dropdown |
| 1 | AWS errors are caught and shown with `st.error()` |
| 2 | "Under the hood" shows `put_object`, `list_objects_v2` and `delete_object` with request ID, latency and cost |

## Submission (Moodle)

**One member submits for the whole group:** the Streamlit app URL, the GitHub repo URL, the app
username and password, and the names of your partners (one, or two in a group of 3).

Questions: @mention Naida or Zoltan on Teams (we may not answer over the weekend).
