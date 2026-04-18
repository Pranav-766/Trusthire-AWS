import json
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import streamlit as st

from app.sanitiser import sanitise
from app.detector import detect
from app.privacy import anonymise
from app.parser import parse_resume
from app.matcher import match
from app.models import JobDescription
from app.validator import is_valid_resume
from app.aws_s3 import upload_resume, save_results
from app.aws_dynamodb import write_candidate, write_threat_report, write_audit
from pipeline import load_resume
from datetime import datetime

st.set_page_config(page_title="TrustHire", page_icon="🔐", layout="wide")
st.title("TrustHire — Secure AI Recruitment Pipeline")

# Load job once
job_path = Path(__file__).parent / "sample_job.json"
job_data = json.loads(job_path.read_text(encoding="utf-8"))
job = JobDescription(**job_data)

# ── Section 1: Upload ──────────────────────────────────────────────────────────
st.subheader("1. Upload Resumes")
uploaded_files = st.file_uploader(
    "Upload one or more resumes",
    type=["pdf", "txt"],
    accept_multiple_files=True,
)

# ── Section 2: Job Description ─────────────────────────────────────────────────
st.subheader("2. Job Description")
col1, col2 = st.columns(2)
with col1:
    st.write(f"**Role:** {job.title}")
    st.write(f"**Min experience:** {job.min_years_experience} years")
with col2:
    st.write("**Required:** " + ", ".join(job.required_skills))
    if job.nice_to_have:
        st.write("**Nice to have:** " + ", ".join(job.nice_to_have))

# ── Section 3: Analyse ─────────────────────────────────────────────────────────
st.subheader("3. Run Analysis")


def process_single(uploaded_file) -> dict:
    """Run the full pipeline for one uploaded file. Returns a result dict."""
    suffix = Path(uploaded_file.name).suffix
    file_bytes = uploaded_file.read()

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    raw_text = load_resume(tmp_path)

    # Validate resume structure
    if not is_valid_resume(raw_text, uploaded_file.name):
        return {
            "filename": uploaded_file.name,
            "rejected": True,
            "reason": "Not a valid resume — missing required structure.",
            "threat": None,
            "candidate": None,
            "result": None,
            "s3_key": None,
        }

    # S3 upload
    s3_key = upload_resume(file_bytes, uploaded_file.name)

    # Sanitise
    san = sanitise(raw_text)

    # Detect
    threat = detect(san.cleaned_text)
    write_threat_report(threat.model_dump(), uploaded_file.name)

    if threat.recommendation == "QUARANTINE":
        return {
            "filename": uploaded_file.name,
            "quarantined": True,
            "rejected": False,
            "threat": threat,
            "candidate": None,
            "result": None,
            "s3_key": s3_key,
        }

    # Redact
    redaction = anonymise(san.cleaned_text)

    # Parse
    candidate = parse_resume(redaction.anonymised_text)

    # Match
    result = match(candidate, job)

    # Persist
    write_candidate(candidate.model_dump(), s3_key)
    pipeline_results = {
        "threat_report": threat.model_dump(),
        "candidate_profile": candidate.model_dump(),
        "match_result": result.model_dump(),
    }
    if s3_key:
        save_results(s3_key, pipeline_results)

    write_audit({
        "filename": uploaded_file.name,
        "threat_score": threat.threat_score,
        "bedrock_model": "amazon.nova-lite-v1:0",
        "s3_key": s3_key or "local-only",
        "processed_at": datetime.utcnow().isoformat(),
    })

    return {
        "filename": uploaded_file.name,
        "quarantined": False,
        "rejected": False,
        "threat": threat,
        "candidate": candidate,
        "result": result,
        "s3_key": s3_key,
    }


if st.button("Analyze Resumes", disabled=not uploaded_files):
    all_results = []

    with st.spinner(f"Processing {len(uploaded_files)} resume(s) concurrently..."):
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(process_single, f): f.name for f in uploaded_files}
            for future in as_completed(futures):
                try:
                    all_results.append(future.result())
                except Exception as e:
                    st.error(f"Error processing {futures[future]}: {e}")

    # Sort by fit_score descending (quarantined go last)
    all_results.sort(key=lambda r: r["result"].fit_score if r["result"] else -1, reverse=True)

    # ── Ranked Summary Table ───────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("Candidate Rankings")

    table_rows = []
    for r in all_results:
        if r.get("rejected"):
            table_rows.append({
                "File": r["filename"],
                "Threat Score": "—",
                "Fit Score": "—",
                "Matched Skills": "—",
                "Missing Skills": "—",
                "Recommendation": "⚪ INVALID FILE",
            })
        elif r["quarantined"]:
            table_rows.append({
                "File": r["filename"],
                "Threat Score": r["threat"].threat_score,
                "Fit Score": "—",
                "Matched Skills": "—",
                "Missing Skills": "—",
                "Recommendation": "🔴 QUARANTINE",
            })
        else:
            rec = r["result"].recommendation
            rec_icon = {"SHORTLIST": "🟢", "MAYBE": "🟡", "REJECT": "🔴"}.get(rec, "")
            threat_rec = r["threat"].recommendation
            threat_icon = {"PASS": "🟢", "REVIEW": "🟡", "QUARANTINE": "🔴"}.get(threat_rec, "")
            table_rows.append({
                "File": r["filename"],
                "Threat Score": f"{threat_icon} {r['threat'].threat_score}",
                "Fit Score": r["result"].fit_score,
                "Matched Skills": ", ".join(r["result"].matched_skills) or "—",
                "Missing Skills": ", ".join(r["result"].missing_skills) or "—",
                "Recommendation": f"{rec_icon} {rec}",
            })

    st.dataframe(table_rows, use_container_width=True)

    # ── Per-Candidate Detail ───────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("Detailed Results")

    for r in all_results:
        with st.expander(f"📄 {r['filename']}", expanded=False):
            if r.get("rejected"):
                st.warning(f"File rejected: {r['reason']}")
                continue

            # Threat
            threat = r["threat"]
            t_color = {"PASS": "green", "REVIEW": "orange", "QUARANTINE": "red"}[threat.recommendation]
            st.markdown(f"**Threat:** :{t_color}[{threat.recommendation}] — score {threat.threat_score}/100")
            if threat.evidence:
                st.write("Evidence:", threat.evidence)

            if r["quarantined"]:
                st.error("Resume quarantined — pipeline halted for this file.")
                continue

            # Candidate profile
            c = r["candidate"]
            st.markdown("**Candidate Profile**")
            mc1, mc2 = st.columns(2)
            with mc1:
                st.metric("Experience", f"{c.total_years_experience} yrs")
                st.metric("Seniority", c.seniority.capitalize())
            with mc2:
                st.write("Skills:", ", ".join(c.skills) or "—")
            if c.roles:
                for role in c.roles:
                    st.write(f"- {role.title} @ {role.company} ({role.duration})")
            if c.education:
                for edu in c.education:
                    year = f", {edu.year}" if edu.year else ""
                    st.write(f"- {edu.degree}, {edu.institution}{year}")

            # Match result
            res = r["result"]
            rec_color = {"SHORTLIST": "green", "MAYBE": "orange", "REJECT": "red"}[res.recommendation]
            st.markdown(f"**Match:** :{rec_color}[{res.recommendation}] — fit score {res.fit_score}/100")
            st.write("Matched:", ", ".join(res.matched_skills) or "—")
            st.write("Missing:", ", ".join(res.missing_skills) or "—")

            if r["s3_key"]:
                st.caption(f"S3: {r['s3_key']}")

elif not uploaded_files:
    st.info("Upload one or more resumes above to begin.")
