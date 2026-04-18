import json
import boto3
from datetime import datetime

_BUCKET = "trusthire-resume-storage"


def _client():
    return boto3.client("s3", region_name="us-east-1")


def upload_resume(file_bytes: bytes, filename: str) -> str | None:
    """Upload resume bytes to S3. Returns the S3 object key or None on failure."""
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    key = f"resumes/{timestamp}_{filename}"
    print(f"[AWS:S3] Uploading resume to S3... (key: {key})")
    try:
        _client().put_object(Bucket=_BUCKET, Key=key, Body=file_bytes)
        print("[AWS:S3] Resume upload succeeded.")
        return key
    except Exception as e:
        print(f"[AWS:S3] Resume upload failed: {e}")
        return None


def save_results(s3_key: str, results: dict) -> None:
    """Save pipeline results JSON alongside the resume in S3."""
    result_key = s3_key.replace("resumes/", "trusthire-results/") + "_results.json"
    print(f"[AWS:S3] Saving pipeline results to S3... (key: {result_key})")
    try:
        _client().put_object(
            Bucket=_BUCKET,
            Key=result_key,
            Body=json.dumps(results, indent=2),
            ContentType="application/json",
        )
        print("[AWS:S3] Results saved to S3.")
    except Exception as e:
        print(f"[AWS:S3] Results save failed: {e}")
