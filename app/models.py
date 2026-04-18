from pydantic import BaseModel, Field
from typing import Literal


class SanitisationResult(BaseModel):
    cleaned_text: str
    removed_items: list[str]


class ThreatReport(BaseModel):
    threat_score: int = Field(ge=0, le=100)
    layers_triggered: list[str]
    evidence: list[str]
    recommendation: Literal["PASS", "REVIEW", "QUARANTINE"]


class RedactionResult(BaseModel):
    anonymised_text: str
    redacted_items: list[str]


class Role(BaseModel):
    title: str
    company: str
    duration: str


class Education(BaseModel):
    degree: str
    institution: str
    year: str | None = None


class CandidateProfile(BaseModel):
    skills: list[str]
    total_years_experience: int
    roles: list[Role]
    education: list[Education]
    seniority: Literal["junior", "mid", "senior", "lead"]


class JobDescription(BaseModel):
    title: str
    required_skills: list[str]
    min_years_experience: int
    nice_to_have: list[str] = []


class MatchResult(BaseModel):
    fit_score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    missing_skills: list[str]
    recommendation: Literal["SHORTLIST", "MAYBE", "REJECT"]
