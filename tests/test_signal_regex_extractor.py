import pytest

from signal_extractor.extractors.regex_extractor import extract


@pytest.mark.parametrize(
    ("text", "salary_min", "salary_max"),
    [
        ("Salary: $80,000-$120,000 USD", 80000, 120000),
        ("Compensation is $80K - $120K", 80000, 120000),
        ("Base pay between 95k and 130k", 95000, 130000),
        ("Range: 110000 to 145000 USD", 110000, 145000),
        ("Competitive salary and benefits.", None, None),
    ],
)
def test_salary_extraction(text, salary_min, salary_max):
    result = extract(text)

    assert result.salary_min == salary_min
    assert result.salary_max == salary_max


@pytest.mark.parametrize(
    ("text", "years"),
    [
        ("5+ years of experience required", 5),
        ("Minimum 7 years building APIs", 7),
        ("3-5 years with Python", 3),
        ("No experience requirement listed", None),
    ],
)
def test_years_experience_extraction(text, years):
    assert extract(text).years_experience_min == years
