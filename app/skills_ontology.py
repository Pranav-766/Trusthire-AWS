import re

# Canonical skill name -> list of aliases/variants
SKILLS_MAP: dict[str, list[str]] = {
    "Python": ["python3", "python 3", "py"],
    "JavaScript": ["js", "javascript", "node.js", "nodejs"],
    "TypeScript": ["ts", "typescript"],
    "Machine Learning": ["ml", "machine-learning", "machine learning", "machinelearning"],
    "Deep Learning": ["dl", "deep-learning", "deep learning"],
    "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow", "tf"],
    "SQL": ["sql", "mysql", "postgresql", "postgres", "sqlite"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Docker": ["docker", "dockerfile"],
    "Kubernetes": ["k8s", "kubernetes"],
    "AWS": ["amazon web services", "aws"],
    "REST APIs": ["rest", "rest api", "restful", "rest apis"],
    "FastAPI": ["fastapi", "fast api"],
    "Django": ["django"],
    "CI/CD": ["ci/cd", "cicd", "github actions", "jenkins", "gitlab ci"],
    "Redis": ["redis"],
    "Git": ["git", "github", "gitlab"],
}

# Fuzzy skill groups: if candidate has any skill in a group,
# it partially counts toward all others in the group
FUZZY_GROUPS: list[set[str]] = [
    {"Machine Learning", "PyTorch", "TensorFlow", "Deep Learning"},
    {"SQL", "PostgreSQL"},
    {"REST APIs", "FastAPI", "Django"},
    {"Docker", "Kubernetes"},
    {"AWS", "CI/CD"},
]


def normalise_skill(raw: str) -> str:
    """Map a raw skill string to its canonical form."""
    lower = raw.strip().lower()
    for canonical, aliases in SKILLS_MAP.items():
        if lower == canonical.lower() or lower in [a.lower() for a in aliases]:
            return canonical
    # Title-case fallback
    return raw.strip().title()


def normalise_skills(skills: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for s in skills:
        norm = normalise_skill(s)
        if norm not in seen:
            seen.add(norm)
            result.append(norm)
    return result


def fuzzy_skill_match(candidate_skills: set[str], required_skills: set[str]) -> set[str]:
    """
    Returns the set of required skills that are matched either directly
    or via fuzzy group membership.
    """
    matched: set[str] = set()
    for req in required_skills:
        if req in candidate_skills:
            matched.add(req)
            continue
        # Check fuzzy groups
        for group in FUZZY_GROUPS:
            if req in group and candidate_skills & group:
                matched.add(req)
                break
    return matched


def extract_years_experience(text: str) -> int | None:
    """
    Extract total years of experience from free text.
    Handles patterns like '3+ years', '2019-2022', 'worked from 2020 to present'.
    """
    import datetime
    current_year = datetime.datetime.now().year

    # Pattern: "X+ years" or "X years"
    match = re.search(r"(\d+)\+?\s*years?", text, re.I)
    if match:
        return int(match.group(1))

    # Pattern: year ranges like "2019-2022" or "2019–2022"
    ranges = re.findall(r"(20\d{2})\s*[-–]\s*(20\d{2}|present|now|current)", text, re.I)
    if ranges:
        total = 0
        for start, end in ranges:
            end_year = current_year if end.lower() in ("present", "now", "current") else int(end)
            total += max(0, end_year - int(start))
        return total if total > 0 else None

    return None


def infer_seniority(years: int, titles: list[str], skills: list[str]) -> str:
    title_text = " ".join(titles).lower()
    skill_text = " ".join(skills).lower()
    combined = title_text + " " + skill_text

    if any(k in combined for k in ("principal", "staff", "lead", "head of", "vp", "director")):
        return "lead"
    if any(k in combined for k in ("senior", "sr.", "sr ")):
        return "senior"
    if years >= 7:
        return "lead"
    if years >= 4:
        return "senior"
    if years >= 2:
        return "mid"
    return "junior"
