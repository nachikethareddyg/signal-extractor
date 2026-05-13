from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RegexExtraction:
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None
    years_experience_min: int | None = None

    def as_dict(self) -> dict[str, int | str | None]:
        return {
            "salary_min": self.salary_min,
            "salary_max": self.salary_max,
            "salary_currency": self.salary_currency,
            "years_experience_min": self.years_experience_min,
        }


_AMOUNT = r"\d{2,3}(?:,\d{3})?|\d{5,6}|\d{2,3}k"
_MONEY = rf"(?:\$|USD\s*)?\s*(?P<amount>{_AMOUNT})"
_RANGE_PATTERNS = [
    re.compile(
        rf"(?:\$|USD\s*)?\s*(?P<low>{_AMOUNT})\s*(?:-|to|–|—)\s*(?:\$|USD\s*)?\s*(?P<high>{_AMOUNT})",
        re.IGNORECASE,
    ),
    re.compile(
        rf"between\s+(?:\$|USD\s*)?\s*(?P<low>{_AMOUNT})\s+and\s+(?:\$|USD\s*)?\s*(?P<high>{_AMOUNT})",
        re.IGNORECASE,
    ),
]
_SINGLE_SALARY = re.compile(_MONEY, re.IGNORECASE)
_YEARS_RANGE = re.compile(
    r"(?P<low>\d{1,2})\s*(?:-|to|–|—)\s*(?P<high>\d{1,2})\+?\s+years?",
    re.IGNORECASE,
)
_YEARS_MIN = re.compile(
    r"(?:(?:minimum|min\.?|at least)\s+)?(?P<years>\d{1,2})\+?\s+years?",
    re.IGNORECASE,
)


def _parse_amount(value: str) -> int:
    normalized = value.lower().replace(",", "").strip()
    if normalized.endswith("k"):
        return int(float(normalized[:-1]) * 1000)
    amount = int(normalized)
    if amount < 1000:
        return amount * 1000
    return amount


def extract(text: str) -> RegexExtraction:
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None

    for pattern in _RANGE_PATTERNS:
        match = pattern.search(text)
        if match:
            salary_min = _parse_amount(match.group("low"))
            salary_max = _parse_amount(match.group("high"))
            salary_currency = "USD"
            break

    if salary_min is None:
        salary_context = re.search(
            r"(?:salary|compensation|base pay|range)[^\n.]{0,60}",
            text,
            re.IGNORECASE,
        )
        if salary_context:
            match = _SINGLE_SALARY.search(salary_context.group(0))
            if match:
                salary_min = _parse_amount(match.group("amount"))
                salary_max = salary_min
                salary_currency = "USD"

    years_experience_min: int | None = None
    years_match = _YEARS_RANGE.search(text)
    if years_match:
        years_experience_min = int(years_match.group("low"))
    else:
        years_match = _YEARS_MIN.search(text)
        if years_match:
            years_experience_min = int(years_match.group("years"))

    return RegexExtraction(
        salary_min=salary_min,
        salary_max=salary_max,
        salary_currency=salary_currency,
        years_experience_min=years_experience_min,
    )
