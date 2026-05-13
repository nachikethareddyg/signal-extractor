from signal_extractor.extractors.llm_extractor import extract


def test_heuristic_llm_fallback_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    result = extract("Remote Senior Engineer role using Python, SQL, AWS, and FastAPI.")

    assert result.fields["remote_policy"] == "remote"
    assert result.fields["is_senior_role"] is True
    assert "Python" in result.fields["required_skills"]
    assert result.error is None
