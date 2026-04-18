import re
import unicodedata
from .models import SanitisationResult


# Zero-width and invisible unicode characters
_ZERO_WIDTH = re.compile(r"[\u200b\u200c\u200d\u200e\u200f\ufeff\u00ad]")

# Unicode control characters (except newline/tab)
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")

# Basic HTML tags
_HTML_TAGS = re.compile(r"<[^>]+>")

# Excessive whitespace (3+ spaces or 2+ blank lines)
_EXCESS_SPACES = re.compile(r" {3,}")
_EXCESS_NEWLINES = re.compile(r"\n{3,}")


def sanitise(text: str) -> SanitisationResult:
    removed: list[str] = []
    cleaned = text

    # Remove zero-width characters
    zw_matches = _ZERO_WIDTH.findall(cleaned)
    if zw_matches:
        removed.append(f"zero-width characters ({len(zw_matches)} found)")
        cleaned = _ZERO_WIDTH.sub("", cleaned)

    # Remove control characters
    ctrl_matches = _CONTROL_CHARS.findall(cleaned)
    if ctrl_matches:
        removed.append(f"control characters ({len(ctrl_matches)} found)")
        cleaned = _CONTROL_CHARS.sub("", cleaned)

    # Strip HTML tags
    html_matches = _HTML_TAGS.findall(cleaned)
    if html_matches:
        removed.append(f"HTML tags ({len(html_matches)} found)")
        cleaned = _HTML_TAGS.sub("", cleaned)

    # Collapse excessive whitespace
    before = cleaned
    cleaned = _EXCESS_SPACES.sub("  ", cleaned)
    cleaned = _EXCESS_NEWLINES.sub("\n\n", cleaned)
    if cleaned != before:
        removed.append("excessive whitespace collapsed")

    cleaned = cleaned.strip()

    return SanitisationResult(cleaned_text=cleaned, removed_items=removed)
