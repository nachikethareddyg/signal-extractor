from signal_extractor.router import ExtractionRouter
from signal_extractor.schemas import ExtractionMode


def test_router_uses_cheapest_methods_and_records_metadata():
    text = """Senior Machine Learning Engineer
Company: DataWorks
Location: New York
Remote role using Python, SQL, AWS, and Docker. Minimum 5 years.
Salary: $145,000-$185,000 USD
"""

    response = ExtractionRouter().extract(text)
    posting = response.posting

    assert posting.salary_min == 145000
    assert posting.salary_max == 185000
    assert posting.years_experience_min == 5
    assert posting.remote_policy == "remote"
    assert posting.extraction_method["salary_min"] == "regex"
    assert posting.extraction_method["company"] == "spacy"
    assert posting.extraction_method["required_skills"] == "llm"


def test_router_comparison_mode_returns_all_method_outputs():
    response = ExtractionRouter().extract("Hybrid Python role. Salary $90k-$120k.", ExtractionMode.COMPARE)

    assert response.comparison is not None
    assert response.comparison.regex["salary_min"] == 90000
    assert response.comparison.llm["remote_policy"] == "hybrid"
