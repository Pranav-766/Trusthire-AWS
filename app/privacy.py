import re
import json
from .models import RedactionResult
from .aws_bedrock import invoke

_EMAIL = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE = re.compile(r"(\+?\d[\d\s\-().]{7,}\d)")
_NAME_HINT = re.compile(r"\b(Name|Full Name|Contact)\s*[:\-]?\s*([A-Z][a-z]+(?:\s[A-Z][a-z]+)+)", re.I)

_BEDROCK_MODEL = "amazon.nova-lite-v1:0"


def _regex_redact(text: str) -> tuple[str, list[str]]:
    redacted: list[str] = []

    def replace(match: re.Match[str], label: str) -> str:
        redacted.append(f"{label}: {match.group()}")
        return f"[{label}]"

    text = _EMAIL.sub(lambda m: replace(m, "EMAIL"), text)
    text = _PHONE.sub(lambda m: replace(m, "PHONE"), text)
    text = _NAME_HINT.sub(lambda m: replace(m, "NAME"), text)
    return text, redacted


def _bedrock_redact(text: str) -> tuple[str, list[str]]:
    prompt = (
        "You are a privacy redaction tool. Replace any remaining personally identifiable "
        "information (full names, addresses, LinkedIn URLs, GitHub usernames, nationality, "
        "date of birth) with [REDACTED]. Return JSON only:\n"
        '{"redacted_text": "...", "items": ["list of what was redacted"]}\n\n'
        f"TEXT:\n{text[:4000]}"
    )
    result_text = invoke(prompt, "PII Redaction", max_tokens=2048)
    if result_text is None:
        return text, []
    try:
        result = json.loads(result_text)
        return result.get("redacted_text", text), result.get("items", [])
    except Exception:
        return text, []


def anonymise(text: str, use_bedrock: bool = True) -> RedactionResult:
    text, regex_items = _regex_redact(text)
    bedrock_items: list[str] = []
    if use_bedrock:
        text, bedrock_items = _bedrock_redact(text)
    return RedactionResult(
        anonymised_text=text,
        redacted_items=regex_items + bedrock_items,
    )
