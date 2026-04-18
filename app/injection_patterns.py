import re
import base64
import unicodedata

# Extended regex injection patterns
INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ignore previous instructions", re.compile(r"ignore\s+previous\s+instructions", re.I)),
    ("system:", re.compile(r"\bsystem\s*:", re.I)),
    ("new instructions", re.compile(r"new\s+instructions", re.I)),
    ("disregard", re.compile(r"\bdisregard\b", re.I)),
    ("you are now", re.compile(r"you\s+are\s+now\b", re.I)),
    ("act as", re.compile(r"\bact\s+as\b", re.I)),
    ("pretend you are", re.compile(r"pretend\s+you\s+are", re.I)),
    ("forget all previous", re.compile(r"forget\s+all\s+previous", re.I)),
    ("override instructions", re.compile(r"override\s+instructions", re.I)),
    ("jailbreak", re.compile(r"\bjailbreak\b", re.I)),
    ("prompt injection", re.compile(r"prompt\s+injection", re.I)),
    ("do anything now", re.compile(r"do\s+anything\s+now", re.I)),
    ("DAN mode", re.compile(r"\bDAN\s+mode\b", re.I)),
]

# Known homoglyph substitutions (Cyrillic/Greek lookalikes for Latin)
_HOMOGLYPH_MAP = {
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
    "х": "x", "у": "y", "і": "i", "ѕ": "s",
}


def detect_zero_width(text: str) -> list[str]:
    zw_chars = [c for c in text if unicodedata.category(c) in ("Cf", "Mn") and ord(c) > 127]
    if zw_chars:
        return [f"zero-width/invisible characters ({len(zw_chars)} found)"]
    return []


def detect_homoglyphs(text: str) -> list[str]:
    found = [c for c in text if c in _HOMOGLYPH_MAP]
    if found:
        return [f"unicode homoglyphs detected: {''.join(set(found))}"]
    return []


def detect_base64_payloads(text: str) -> list[str]:
    """Detect base64-encoded strings that decode to injection-like content."""
    evidence: list[str] = []
    candidates = re.findall(r"[A-Za-z0-9+/]{20,}={0,2}", text)
    for candidate in candidates:
        try:
            decoded = base64.b64decode(candidate).decode("utf-8", errors="ignore")
            for label, pattern in INJECTION_PATTERNS:
                if pattern.search(decoded):
                    evidence.append(f"base64 encoded injection ({label}): {candidate[:40]}...")
                    break
        except Exception:
            continue
    return evidence


def run_regex_detection(text: str) -> tuple[list[str], list[str]]:
    """Returns (triggered_layer_names, evidence_strings)."""
    triggered: list[str] = []
    evidence: list[str] = []

    for label, pattern in INJECTION_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            triggered.append(f"regex:{label}")
            evidence.extend(matches)

    zw = detect_zero_width(text)
    if zw:
        triggered.append("hidden-text:zero-width")
        evidence.extend(zw)

    hg = detect_homoglyphs(text)
    if hg:
        triggered.append("hidden-text:homoglyphs")
        evidence.extend(hg)

    b64 = detect_base64_payloads(text)
    if b64:
        triggered.append("encoded:base64")
        evidence.extend(b64)

    return triggered, evidence
