from __future__ import annotations

from typing import Any

from signal_extractor.extractors import llm_extractor, regex_extractor, spacy_extractor
from signal_extractor.schemas import ExtractResponse, ExtractionMode, JobPosting, MethodComparison


REGEX_FIELDS = {"salary_min", "salary_max", "salary_currency", "years_experience_min"}
SPACY_FIELDS = {"title", "company", "location"}
LLM_FIELDS = {"required_skills", "nice_to_have_skills", "remote_policy", "is_senior_role"}
CONFIDENCE_THRESHOLD = 0.55


class ExtractionRouter:
    def extract(self, text: str, mode: ExtractionMode | str = ExtractionMode.ROUTED) -> ExtractResponse:
        mode = ExtractionMode(mode)
        regex_result = regex_extractor.extract(text)
        spacy_result = spacy_extractor.extract(text)
        llm_result = llm_extractor.extract(text)

        if mode is ExtractionMode.LLM_ONLY:
            posting = self._posting_from_llm(llm_result)
            return ExtractResponse(
                posting=posting,
                mode=mode,
                routing_notes=["LLM-only baseline used for all semantic fields."],
            )

        fields: dict[str, Any] = {}
        extraction_method: dict[str, str] = {}
        confidence: dict[str, float] = {}
        notes: list[str] = []

        regex_data = regex_result.as_dict()
        spacy_data = spacy_result.as_dict()
        llm_data = llm_result.fields

        for field in REGEX_FIELDS:
            value = regex_data.get(field)
            if value is not None:
                fields[field] = value
                extraction_method[field] = "regex"
                confidence[field] = 0.98
            elif field in llm_data and llm_data[field] is not None:
                fields[field] = llm_data[field]
                extraction_method[field] = "llm_fallback"
                confidence[field] = llm_result.confidence.get(field, 0.6)
                notes.append(f"{field}: regex returned nothing, used LLM fallback.")

        for field in SPACY_FIELDS:
            value = spacy_data.get(field)
            if value:
                fields[field] = value
                extraction_method[field] = "spacy"
                confidence[field] = 0.78
            elif field in llm_data and llm_data[field]:
                fields[field] = llm_data[field]
                extraction_method[field] = "llm_fallback"
                confidence[field] = llm_result.confidence.get(field, 0.6)
                notes.append(f"{field}: spaCy returned nothing, used LLM fallback.")

        for field in LLM_FIELDS:
            value = llm_data.get(field)
            if value not in (None, [], ""):
                fields[field] = value
                extraction_method[field] = "llm"
                confidence[field] = llm_result.confidence.get(field, 0.65)

        posting = JobPosting(
            **fields,
            extraction_method=extraction_method,
            confidence=confidence,
            estimated_cost_usd=llm_result.cost_usd,
            requires_human_review=any(score < CONFIDENCE_THRESHOLD for score in confidence.values())
            or bool(llm_result.error),
        )

        comparison = None
        if mode is ExtractionMode.COMPARE:
            comparison = MethodComparison(
                regex=regex_data,
                spacy=spacy_data,
                llm=llm_result.as_dict(),
            )
            notes.append("Comparison mode ran regex, spaCy, and LLM paths side by side.")

        return ExtractResponse(posting=posting, mode=mode, routing_notes=notes, comparison=comparison)

    def _posting_from_llm(self, result: llm_extractor.LLMExtraction) -> JobPosting:
        methods = {field: "llm" for field in result.fields}
        return JobPosting(
            **result.fields,
            extraction_method=methods,
            confidence=result.confidence,
            estimated_cost_usd=result.cost_usd,
            requires_human_review=any(score < CONFIDENCE_THRESHOLD for score in result.confidence.values())
            or bool(result.error),
        )
