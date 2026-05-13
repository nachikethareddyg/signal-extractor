from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache


FALSE_POSITIVES = {
    "senior engineer",
    "software engineer",
    "spring boot",
    "python",
    "java",
    "aws",
    "react",
    "remote",
    "hybrid",
}


@dataclass(frozen=True)
class SpacyExtraction:
    title: str | None = None
    company: str | None = None
    location: str | None = None

    def as_dict(self) -> dict[str, str | None]:
        return {
            "title": self.title,
            "company": self.company,
            "location": self.location,
        }


@lru_cache(maxsize=1)
def _load_nlp():
    try:
        import spacy

        try:
            return spacy.load("en_core_web_sm")
        except OSError:
            nlp = spacy.blank("en")
            ruler = nlp.add_pipe("entity_ruler")
            ruler.add_patterns(
                [
                    {"label": "GPE", "pattern": "New York"},
                    {"label": "GPE", "pattern": "San Francisco"},
                    {"label": "GPE", "pattern": "Austin"},
                    {"label": "GPE", "pattern": "Seattle"},
                    {"label": "GPE", "pattern": "Remote"},
                    {"label": "ORG", "pattern": "Acme"},
                    {"label": "ORG", "pattern": "Globex"},
                    {"label": "ORG", "pattern": "DataWorks"},
                ]
            )
            return nlp
    except ImportError:
        return None


def _clean_entities(values: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for value in values:
        item = value.strip(" ,.;:-")
        key = item.casefold()
        if len(item) < 2 or key in FALSE_POSITIVES or key in seen:
            continue
        cleaned.append(item)
        seen.add(key)
    return cleaned


def _title_from_text(text: str) -> str | None:
    patterns = [
        r"(?:job title|title|role)\s*:\s*(?P<title>[^\n]+)",
        r"(?:hiring|seeking)\s+(?:a\s+|an\s+)?(?P<title>[A-Z][A-Za-z0-9 /+-]+(?:Engineer|Developer|Manager|Scientist|Analyst|Architect))",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group("title").strip(" .")
    first_line = text.strip().splitlines()[0] if text.strip() else ""
    if 3 <= len(first_line) <= 90 and any(
        word in first_line.lower()
        for word in ["engineer", "developer", "manager", "scientist", "analyst", "architect"]
    ):
        return first_line.strip()
    return None


def extract(text: str) -> SpacyExtraction:
    title = _title_from_text(text)
    company_match = re.search(r"(?:company|employer)\s*:\s*(?P<company>[^\n]+)", text, re.IGNORECASE)
    location_match = re.search(r"(?:location)\s*:\s*(?P<location>[^\n]+)", text, re.IGNORECASE)
    explicit_company = company_match.group("company").strip(" .") if company_match else None
    explicit_location = location_match.group("location").strip(" .") if location_match else None

    nlp = _load_nlp()
    if nlp is None:
        return SpacyExtraction(title=title, company=explicit_company, location=explicit_location)

    doc = nlp(text[:5000])
    orgs = _clean_entities([ent.text for ent in doc.ents if ent.label_ == "ORG"])
    locations = _clean_entities([ent.text for ent in doc.ents if ent.label_ in {"GPE", "LOC"}])

    return SpacyExtraction(
        title=title,
        company=explicit_company or (orgs[0] if orgs else None),
        location=explicit_location or (locations[0] if locations else None),
    )
