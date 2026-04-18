import re

# Minimum number of resume indicators required to pass validation
_MIN_INDICATORS = 2

_RESUME_INDICATORS = [
    re.compile(r"\bexperience\b", re.I),
    re.compile(r"\beducation\b", re.I),
    re.compile(r"\bskills\b", re.I),
    re.compile(r"\bprojects\b", re.I),
    re.compile(r"\bwork history\b", re.I),
    re.compile(r"\binternship\b", re.I),
    re.compile(r"\bcertification\b", re.I),
    re.compile(r"\bsummary\b", re.I),
]

# Filenames that are clearly not resumes
_DEPENDENCY_FILENAMES = {
    "requirements.txt", "package.json", "poetry.lock",
    "pipfile", "pipfile.lock", "yarn.lock", "gemfile",
    "go.mod", "cargo.toml", "pom.xml",
}


def is_valid_resume(text: str, filename: str = "") -> bool:
    """
    Returns True if the text looks like a resume.
    Logs validation outcome to stdout.
    """
    # Reject known dependency/config filenames immediately
    if filename.lower() in _DEPENDENCY_FILENAMES:
        print(f"[Validation] File rejected: '{filename}' is a dependency file, not a resume.")
        return False

    matched = sum(1 for pattern in _RESUME_INDICATORS if pattern.search(text))

    if matched >= _MIN_INDICATORS:
        print(f"[Validation] Resume structure detected ({matched} indicators found).")
        return True

    print(f"[Validation] Resume rejected — invalid structure (only {matched} indicator(s) found).")
    return False
