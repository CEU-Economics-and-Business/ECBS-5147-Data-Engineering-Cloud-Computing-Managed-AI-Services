import datetime
import json
import urllib.error
import urllib.request

import boto3

# Set your username here - must match the bucket created in the notebook
# Bucket name: <username>-wikidata
S3_WIKI_BUCKET = "<username>-wikidata"


def handler(event, context):
    """
    Lambda handler for Wikipedia edits ETL pipeline.

    Optional date parameter:
      - test event / direct invoke: {"date": "2025-11-25"}
      - function URL: https://<function-url>/?date=2025-11-25
    If not provided, defaults to 21 days ago.
    """
    # Get date from the event or from the function URL's query string
    query_params = event.get("queryStringParameters") or {}
    date_str = event.get("date") or query_params.get("date")
    if date_str:
        date = datetime.datetime.strptime(date_str, "%Y-%m-%d")
    else:
        # No date given: default to 21 days ago
        date = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=21)

    # Extract: fetch from Wikipedia API
    url = f"https://wikimedia.org/api/rest_v1/metrics/edited-pages/top-by-edits/en.wikipedia/user/content/{date.strftime('%Y/%m/%d')}"
    # urllib is in the standard library, so the Lambda needs no extra layer or package
    request = urllib.request.Request(url, headers={"User-Agent": "curl/7.68.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            wiki_response = json.loads(response.read())
    except urllib.error.HTTPError as e:
        raise Exception(f"Wikipedia API error: {e.code} - {e.read().decode()}") from e

    # Transform: convert to JSON Lines
    top_edits = wiki_response["items"][0]["results"][0]["top"]
    current_time = datetime.datetime.now(datetime.timezone.utc)

    json_lines = ""
    for page in top_edits:
        record = {
            "title": page["page_title"],
            "edits": page["edits"],
            "date": date.strftime("%Y-%m-%d"),
            "retrieved_at": current_time.replace(tzinfo=None).isoformat(),
        }
        json_lines += json.dumps(record) + "\n"

    # Load: upload to S3
    s3 = boto3.client("s3")
    s3_key = f"raw-edits/raw-edits-{date.strftime('%Y-%m-%d')}.json"
    s3.put_object(Bucket=S3_WIKI_BUCKET, Key=s3_key, Body=json_lines)

    message = f"Uploaded {len(top_edits)} records to s3://{S3_WIKI_BUCKET}/{s3_key}"
    if not date_str:
        message += (
            f". No date parameter was specified, so the date was auto-calculated "
            f"as 21 days ago ({date.strftime('%Y-%m-%d')})"
        )

    return {
        "statusCode": 200,
        "body": message,
    }
