from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any

try:
    import tiktoken
except ImportError:  # pragma: no cover - optional runtime dependency
    tiktoken = None

from signal_extractor.schemas import JobPosting


MODEL = "gpt-4o-mini"
INPUT_COST_PER_1M = 0.15
OUTPUT_COST_PER_1M = 0.60
MAX_INPUT_TOKENS = 4000


@dataclass(frozen=True)
class LLMExtraction:
    fields: dict[str, Any] = field(default_factory=dict)
    confidence: dict[str, float] = field(default_factory=dict)
    cost_usd: float = 0.0
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            **self.fields,
            "confidence": self.confidence,
            "cost_usd": self.cost_usd,
            "error": self.error,
        }


_ENCODING_CACHE: Any = None
_ENCODING_UNAVAILABLE = False


def _count_tokens(text: str) -> int:
    """Estimate token count.

    Uses tiktoken when it is importable *and* its encoding file is reachable.
    tiktoken downloads the encoding on first use, so offline environments,
    sandboxes, and restricted CI would otherwise raise here. In those cases we
    fall back to a cheap character-based estimate so extraction (and the
    keyless heuristic path) keeps working.
    """
    global _ENCODING_CACHE, _ENCODING_UNAVAILABLE

    def _estimate() -> int:
        return max(1, len(text) // 4)

    if tiktoken is None or _ENCODING_UNAVAILABLE:
        return _estimate()

    if _ENCODING_CACHE is None:
        try:
            _ENCODING_CACHE = tiktoken.encoding_for_model(MODEL)
        except Exception:
            # Network download blocked or model unknown; degrade gracefully.
            _ENCODING_UNAVAILABLE = True
            return _estimate()

    try:
        return len(_ENCODING_CACHE.encode(text))
    except Exception:
        _ENCODING_UNAVAILABLE = True
        return _estimate()


def _truncate_to_budget(text: str) -> str:
    if _count_tokens(text) <= MAX_INPUT_TOKENS:
        return text
    return text[: MAX_INPUT_TOKENS * 4]


def _heuristic_extract(text: str) -> LLMExtraction:
    """Local fallback used for demos/tests when no OpenAI key is configured."""
    lower = text.lower()
    known_skills = [
        "Python",
        "SQL",
        "AWS",
        "Docker",
        "Kubernetes",
        "React",
        "TypeScript",
        "Java",
        "Spark",
        "FastAPI",
        "Machine Learning",
        "NLP",
        "Pandas",
    ]
    required = [skill for skill in known_skills if re.search(rf"\b{re.escape(skill)}\b", text, re.IGNORECASE)]
    nice_to_have: list[str] = []
    if "nice to have" in lower or "preferred" in lower:
        nice_to_have = required[-2:]
        required = required[:-2] or required

    if "hybrid" in lower:
        remote_policy = "hybrid"
    elif "remote" in lower or "work from anywhere" in lower:
        remote_policy = "remote"
    elif "onsite" in lower or "on-site" in lower:
        remote_policy = "onsite"
    else:
        remote_policy = "unspecified"

    title_match = re.search(
        r"(senior|staff|principal|lead|manager|director)",
        lower,
    )
    fields = {
        "required_skills": required,
        "nice_to_have_skills": nice_to_have,
        "remote_policy": remote_policy,
        "is_senior_role": bool(title_match),
    }
    confidence = {
        "required_skills": 0.68 if required else 0.25,
        "nice_to_have_skills": 0.55 if nice_to_have else 0.3,
        "remote_policy": 0.82 if remote_policy != "unspecified" else 0.4,
        "is_senior_role": 0.76,
    }
    return LLMExtraction(fields=fields, confidence=confidence)


def _schema() -> dict[str, Any]:
    schema = JobPosting.model_json_schema()
    properties = schema["properties"]
    return {
        "name": "job_posting_extraction",
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "required_skills": properties["required_skills"],
                "nice_to_have_skills": properties["nice_to_have_skills"],
                "remote_policy": properties["remote_policy"],
                "is_senior_role": properties["is_senior_role"],
                "confidence": {
                    "type": "object",
                    "additionalProperties": {"type": "number", "minimum": 0, "maximum": 1},
                },
            },
            "required": [
                "required_skills",
                "nice_to_have_skills",
                "remote_policy",
                "is_senior_role",
                "confidence",
            ],
        },
        "strict": True,
    }


def extract(text: str, *, force_api: bool = False) -> LLMExtraction:
    truncated = _truncate_to_budget(text)
    if not os.getenv("OPENAI_API_KEY") and not force_api:
        return _heuristic_extract(truncated)

    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover - dependency guard
        return LLMExtraction(error=f"OpenAI package unavailable: {exc}")

    prompt = (
        "Extract structured job posting fields from the text. "
        "Use only information present in the text. Rate confidence per field from 0 to 1.\n\n"
        f"{truncated}"
    )
    client = OpenAI()
    input_tokens = _count_tokens(prompt)
    last_error: str | None = None

    for _ in range(2):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_schema", "json_schema": _schema()},
            )
            content = response.choices[0].message.content or "{}"
            data = json.loads(content)
            output_tokens = _count_tokens(content)
            cost = (input_tokens * INPUT_COST_PER_1M + output_tokens * OUTPUT_COST_PER_1M) / 1_000_000
            confidence = data.pop("confidence", {})
            return LLMExtraction(fields=data, confidence=confidence, cost_usd=cost)
        except Exception as exc:  # pragma: no cover - network/API path
            last_error = str(exc)

    return LLMExtraction(error=last_error)
