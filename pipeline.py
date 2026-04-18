import json
from datetime import datetime
from pathlib import Path
from pypdf import PdfReader

from app.sanitiser import sanitise
from app.detector import detect
from app.privacy import anonymise
from app.parser import parse_resume
from app.matcher import match
from app.models import JobDescription
from app.validator import is_valid_resume
from app.aws_s3 import upload_resume, save_results
from app.aws_dynamodb import write_candidate, write_threat_report, write_audit


def load_resume(path: str) -> str:
    if path.endswith(".txt"):
        return Path(path).read_text(encoding="utf-8")
    if path.endswith(".pdf"):
        reader = PdfReader(path)
        return "".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError("Unsupported file type. Use .txt or .pdf")


def run_pipeline(resume_path: str, job_path: str) -> dict | None:
    filename = Path(resume_path).name

    # 1. Load resume
    raw_resume = load_resume(resume_path)
    print("=== [1] Resume loaded ===")

    # Validate structure
    if not is_valid_resume(raw_resume, filename):
        print("[Validation] File rejected: not a resume.")
        return None

    # Upload to S3
    s3_key = upload_resume(raw_resume.encode("utf-8"), filename)

    # 2. Sanitise
    san_result = sanitise(raw_resume)
    print(f"=== [2] Sanitised — removed: {san_result.removed_items} ===")

    # 3. Injection detection
    threat = detect(san_result.cleaned_text)
    print(f"=== [3] Threat: score={threat.threat_score} recommendation={threat.recommendation} ===")
    write_threat_report(threat.model_dump(), filename)

    if threat.recommendation == "QUARANTINE":
        print("PIPELINE HALTED: Resume quarantined.")
        print(threat.model_dump_json(indent=2))
        return None

    # 4. Privacy redaction
    redaction = anonymise(san_result.cleaned_text)
    print(f"=== [4] Redacted: {redaction.redacted_items} ===")

    # 5. Parse
    candidate = parse_resume(redaction.anonymised_text)
    print("=== [5] Candidate profile ===")
    print(candidate.model_dump_json(indent=2))

    # 6. Load job
    job_data = json.loads(Path(job_path).read_text(encoding="utf-8"))
    job = JobDescription(**job_data)
    print(f"=== [6] Job: {job.title} ===")

    # 7. Match
    result = match(candidate, job)
    print("=== [7] Match result ===")
    print(result.model_dump_json(indent=2))

    # Persist to DynamoDB
    write_candidate(candidate.model_dump(), s3_key)

    # Save results to S3
    pipeline_results = {
        "threat_report": threat.model_dump(),
        "candidate_profile": candidate.model_dump(),
        "match_result": result.model_dump(),
    }
    if s3_key:
        save_results(s3_key, pipeline_results)

    # Audit trail
    write_audit({
        "filename": filename,
        "threat_score": threat.threat_score,
        "bedrock_model": "amazon.nova-lite-v1:0",
        "s3_key": s3_key or "local-only",
        "processed_at": datetime.utcnow().isoformat(),
    })

    return pipeline_results


if __name__ == "__main__":
    import sys
    resume = sys.argv[1] if len(sys.argv) > 1 else "sample_resume.txt"
    job = sys.argv[2] if len(sys.argv) > 2 else "sample_job.json"
    run_pipeline(resume, job)
