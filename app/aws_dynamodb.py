import boto3
import uuid
from datetime import datetime
from typing import Any

_REGION = "us-east-1"
_TABLE_CANDIDATES = "trusthire_candidates"
_TABLE_THREATS = "trusthire_threat_reports"
_TABLE_JOBS = "trusthire_jobs"


def _resource():
    return boto3.resource("dynamodb", region_name=_REGION)


def write_candidate(profile: dict, s3_key: str | None = None) -> str | None:
    """Write a candidate profile to DynamoDB. Returns candidate_id or None."""
    candidate_id = str(uuid.uuid4())
    print("[AWS:DynamoDB] Writing candidate profile...")
    try:
        table = _resource().Table(_TABLE_CANDIDATES)
        item: dict[str, Any] = {
            "candidate_id": candidate_id,
            "timestamp": datetime.utcnow().isoformat(),
            **profile,
        }
        if s3_key:
            item["s3_key"] = s3_key
        table.put_item(Item=item)
        print("[AWS:DynamoDB] Write succeeded.")
        return candidate_id
    except Exception as e:
        print(f"[AWS:DynamoDB] Write failed: {e}")
        return None


def write_threat_report(report: dict, filename: str) -> str | None:
    """Write a threat report to DynamoDB. Returns document_id or None."""
    document_id = str(uuid.uuid4())
    print("[AWS:DynamoDB] Writing threat report...")
    try:
        table = _resource().Table(_TABLE_THREATS)
        table.put_item(Item={
            "document_id": document_id,
            "filename": filename,
            "timestamp": datetime.utcnow().isoformat(),
            **report,
        })
        print("[AWS:DynamoDB] Write succeeded.")
        return document_id
    except Exception as e:
        print(f"[AWS:DynamoDB] Write failed: {e}")
        return None


def write_job(job: dict) -> str | None:
    """Write a job description to DynamoDB. Returns job_id or None."""
    job_id = str(uuid.uuid4())
    print("[AWS:DynamoDB] Writing job description...")
    try:
        table = _resource().Table(_TABLE_JOBS)
        table.put_item(Item={
            "job_id": job_id,
            "timestamp": datetime.utcnow().isoformat(),
            **job,
        })
        print("[AWS:DynamoDB] Write succeeded.")
        return job_id
    except Exception as e:
        print(f"[AWS:DynamoDB] Write failed: {e}")
        return None


def write_audit(record: dict) -> None:
    """Append an audit record to the candidates table under a dedicated audit key."""
    print("[AWS:DynamoDB] Writing audit record...")
    try:
        table = _resource().Table(_TABLE_CANDIDATES)
        table.put_item(Item={
            "candidate_id": f"audit_{uuid.uuid4()}",
            "timestamp": datetime.utcnow().isoformat(),
            **record,
        })
        print("[AWS:DynamoDB] Audit record written.")
    except Exception as e:
        print(f"[AWS:DynamoDB] Audit write failed: {e}")
