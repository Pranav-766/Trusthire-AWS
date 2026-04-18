from .models import CandidateProfile, JobDescription, MatchResult
from .skills_ontology import normalise_skills, fuzzy_skill_match


def match(candidate: CandidateProfile, job: JobDescription) -> MatchResult:
    candidate_skills = set(normalise_skills(candidate.skills))
    required_skills = set(normalise_skills(job.required_skills))
    nice_to_have = set(normalise_skills(job.nice_to_have))

    # Fuzzy matching for required and nice-to-have
    matched_required = fuzzy_skill_match(candidate_skills, required_skills)
    matched_nice = fuzzy_skill_match(candidate_skills, nice_to_have)
    missing = required_skills - matched_required

    skill_score = 0.0
    if required_skills:
        skill_score += (len(matched_required) / len(required_skills)) * 70
    if nice_to_have:
        skill_score += (len(matched_nice) / len(nice_to_have)) * 30

    exp_score = 0.0
    if job.min_years_experience > 0:
        exp_score = min(100.0, (candidate.total_years_experience / job.min_years_experience) * 100)
    else:
        exp_score = 100.0

    fit_score = int(skill_score * 0.7 + exp_score * 0.3)
    fit_score = max(0, min(100, fit_score))

    if fit_score >= 70:
        recommendation = "SHORTLIST"
    elif fit_score >= 45:
        recommendation = "MAYBE"
    else:
        recommendation = "REJECT"

    return MatchResult(
        fit_score=fit_score,
        matched_skills=sorted(matched_required | matched_nice),
        missing_skills=sorted(missing),
        recommendation=recommendation,
    )
