# In-class practice: upload a file to S3 from Streamlit

You've seen [ECBS-5147-DE1-streamlit-s3-list](https://github.com/CEU-Economics-and-Business/ECBS-5147-DE1-streamlit-s3-list),
which lists your S3 buckets behind a login. Now extend it into an app that uploads a file to a
bucket and shows what's in it. About 30-45 minutes. Use AI if you like, but read what it writes.

## Setup

1. Create a bucket for yourself in `eu-west-1` (S3 console, or `aws s3 mb s3://<your-name>-upload-practice`).
   Everyone can write to every bucket in our account, so **only upload into your own**.
2. Copy `streamlit_app.py`, `pyproject.toml`, `.gitignore` and your `.env` from the s3-list example
   into a new folder, and run it once:

   ```
   uv run --env-file .env streamlit run streamlit_app.py
   ```

## Tasks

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
4. **Errors.** Wrap the upload and the listing in `try` / `except (ClientError, BotoCoreError)` and
   show the error with `st.error()` instead of a stack trace. Try it: change a character of
   `AWS_SECRET_ACCESS_KEY` in your `.env` and restart the app.
5. **Costs.** Add `put_object` and `list_objects_v2` to the `PRICES` table. Look up the price of
   PUT and LIST requests for S3 Standard in eu-west-1 on the
   [S3 pricing page](https://aws.amazon.com/s3/pricing/).

## Check yourself

- Upload a file, and it shows up in the table without reloading the page.
- The "Under the hood" panel shows a `put_object` row with a request ID, the latency and a cost.
- Find your file in the S3 console too.
- Delete your test files (and the bucket, if you don't need it) when you're done.

## Bonus

- Deploy it to Streamlit Community Cloud: paste your `.env` into *App settings → Secrets*.
- Add a *Delete* button for a selected file (`s3.delete_object`), logged in "Under the hood".

Solution: [ECBS-5147-DE1-streamlit-s3-upload](https://github.com/CEU-Economics-and-Business/ECBS-5147-DE1-streamlit-s3-upload).
