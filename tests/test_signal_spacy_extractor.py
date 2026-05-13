from signal_extractor.extractors.spacy_extractor import extract


def test_extracts_explicit_company_location_and_title():
    text = """Title: Senior Data Engineer
Company: DataWorks
Location: Austin, TX
"""

    result = extract(text)

    assert result.title == "Senior Data Engineer"
    assert result.company == "DataWorks"
    assert result.location == "Austin, TX"


def test_filters_common_false_positive_entities():
    text = "Senior Software Engineer using Spring Boot, Python, and AWS. Location: Seattle."

    result = extract(text)

    assert result.company is None
    assert result.location == "Seattle"
