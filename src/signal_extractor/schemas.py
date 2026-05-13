from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class ExtractionMode(str, Enum):
    ROUTED = "routed"
    COMPARE = "compare"
    LLM_ONLY = "llm_only"


RemotePolicy = Literal["onsite", "hybrid", "remote", "unspecified"]


class JobPosting(BaseModel):
    title: str = ""
    company: str | None = None
    location: str | None = None
    remote_policy: RemotePolicy = "unspecified"
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None
    years_experience_min: int | None = None
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    is_senior_role: bool | None = None
    extraction_method: dict[str, str] = Field(default_factory=dict)
    confidence: dict[str, float] = Field(default_factory=dict)
    requires_human_review: bool = False
    estimated_cost_usd: float = 0.0

    @field_validator("required_skills", "nice_to_have_skills")
    @classmethod
    def dedupe_skills(cls, values: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned: list[str] = []
        for value in values:
            skill = value.strip()
            key = skill.casefold()
            if skill and key not in seen:
                cleaned.append(skill)
                seen.add(key)
        return cleaned

    @model_validator(mode="after")
    def normalize_salary_range(self) -> "JobPosting":
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            self.salary_min, self.salary_max = self.salary_max, self.salary_min
        return self


class ExtractRequest(BaseModel):
    text: str = Field(min_length=1)
    mode: ExtractionMode = ExtractionMode.ROUTED


class MethodComparison(BaseModel):
    regex: dict[str, Any] = Field(default_factory=dict)
    spacy: dict[str, Any] = Field(default_factory=dict)
    llm: dict[str, Any] = Field(default_factory=dict)


class ExtractResponse(BaseModel):
    posting: JobPosting
    mode: ExtractionMode
    routing_notes: list[str] = Field(default_factory=list)
    comparison: MethodComparison | None = None
