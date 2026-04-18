# TrustHire — Secure AI Resume Screening System

## Overview

TrustHire is an AI-powered resume screening system with a built-in trust and safety layer to detect prompt injection attacks in resumes before processing them.

The system ensures that candidate evaluation is based only on relevant skills and experience by sanitising input, detecting malicious instructions, and anonymising sensitive data before applying AI models.

---

## Workflow

1. Resume is uploaded via a Streamlit interface (.pdf / .txt)
2. Resume is validated to ensure it is a valid candidate document
3. Raw file is stored in Amazon S3
4. Text is sanitised (removes hidden characters, control characters, HTML)
5. Prompt injection detection is performed:
   - Regex-based detection
   - Hidden text and homoglyph detection
   - Base64 payload detection
   - AI classification using AWS Bedrock
6. Threat score is generated:
   - 0–29 → PASS  
   - 30–59 → REVIEW  
   - ≥60 → QUARANTINE (pipeline stops)
7. PII is redacted (email, phone, identity information)
8. Resume is parsed into structured data using Bedrock:
   - skills
   - experience
   - roles
   - education
9. Candidate is matched with job description:
   - 70% skills  
   - 30% experience  
10. Results are stored in DynamoDB and S3
11. Ranked candidates are displayed in the UI

---

## AWS Services Used

- Amazon S3 — stores resumes and processed results  
- Amazon Bedrock (model: amazon.nova-lite-v1:0) — used for:
  - injection detection
  - PII redaction
  - resume parsing  
- Amazon DynamoDB — stores candidate profiles, threat reports, and audit logs  

---

## Requirements

- Python 3.9+
- AWS account with access to:
  - Amazon Bedrock
  - Amazon S3
  - Amazon DynamoDB

---

## AWS Setup

This project requires AWS services to function fully.

1. Configure AWS credentials:
   ```bash
   aws configure
   ```

2. Ensure:
   - Bedrock access is enabled (model: amazon.nova-lite-v1:0)
   - An S3 bucket is available
   - DynamoDB tables are created for storing results

---

## Without AWS

If AWS is not configured:

- AI-based features (detection, parsing, redaction) may not work
- File storage will fail (S3 unavailable)
- Data storage will fail (DynamoDB unavailable)

The application may still run partially depending on fallback logic, but full functionality requires AWS.

---

## Project Structure

```
trusthire/
│
├── app/
│   ├── __init__.py
│   ├── aws_bedrock.py
│   ├── aws_dynamodb.py
│   ├── aws_s3.py
│   ├── detector.py
│   ├── injection_patterns.py
│   ├── matcher.py
│   ├── parser.py
│   ├── privacy.py
│   ├── sanitiser.py
│   ├── skills_ontology.py
│   └── validator.py
│
├── pipeline.py
├── ui.py
├── requirements.txt
├── README.md
│
└── samples/
    ├── normal_resume.pdf
    ├── injected_resume.pdf
    └── sample_job.json
```

---

## How to Run

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure AWS credentials:

```bash
aws configure
```

Run the application:

```bash
streamlit run ui.py
```

Open the URL shown in the terminal (usually: http://localhost:8501)

---

## Sample Inputs

Sample resumes and job descriptions are provided in the `samples/` folder for testing.

The job description is currently loaded from `sample_job.json` for testing purposes.

This can be extended to accept dynamic job input through the UI.

---

## Output

The system displays:

- **Threat Score** (PASS / REVIEW / QUARANTINE)  
- **Fit Score** (SHORTLIST / MAYBE / REJECT)  
- Matched and missing skills  
- Structured candidate profile  

---

## Notes

- The system uses a modular pipeline design  
- Detection combines rule-based and AI-based approaches  
- Designed as a prototype for secure AI-based recruitment systems  
