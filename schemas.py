"""Request bodies for the social and jobs API."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def _clean_skills(values: list[str]) -> list[str]:
    seen, out = set(), []
    for raw in values:
        skill = raw.strip()[:40]
        if skill and skill.lower() not in seen:
            seen.add(skill.lower())
            out.append(skill)
    return out[:30]


class SignupIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., pattern=EMAIL_PATTERN, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    role: Literal["candidate", "recruiter"] = "candidate"


class LoginIn(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=128)


class ProfileIn(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    headline: str = Field("", max_length=200)
    about: str = Field("", max_length=2000)
    location: str = Field("", max_length=120)
    skills: list[str] = Field(default_factory=list)

    @field_validator("skills")
    @classmethod
    def clean(cls, v: list[str]) -> list[str]:
        return _clean_skills(v)


class ExperienceIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    company: str = Field(..., min_length=1, max_length=150)
    start: str = Field("", max_length=20)
    end: str | None = Field(None, max_length=20)
    description: str = Field("", max_length=2000)


class EducationIn(BaseModel):
    school: str = Field(..., min_length=1, max_length=150)
    degree: str = Field("", max_length=150)
    year: str = Field("", max_length=10)


class JobIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    company: str = Field(..., min_length=1, max_length=150)
    location: str = Field("", max_length=120)
    description: str = Field(..., min_length=1, max_length=5000)
    skills: list[str] = Field(default_factory=list)
    num_questions: int = Field(3, ge=1, le=5)
    difficulty: Literal["easy", "medium", "hard"] = "medium"

    @field_validator("skills")
    @classmethod
    def clean(cls, v: list[str]) -> list[str]:
        return _clean_skills(v)


class JobPatch(BaseModel):
    is_open: bool


class SubmitIn(BaseModel):
    answers: list[str] = Field(..., min_length=1, max_length=5)

    @field_validator("answers")
    @classmethod
    def limit_length(cls, v: list[str]) -> list[str]:
        return [a[:8000] for a in v]
