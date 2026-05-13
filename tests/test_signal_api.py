from fastapi.testclient import TestClient

from signal_extractor.api import app


def test_health_returns_ok():
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}


def test_extract_endpoint_returns_structured_posting():
    client = TestClient(app)

    response = client.post(
        "/extract",
        json={"text": "Company: DataWorks\nLocation: Austin\nRemote Python role. Salary $100k-$130k."},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["posting"]["salary_min"] == 100000
    assert payload["posting"]["remote_policy"] == "remote"
    assert payload["posting"]["extraction_method"]["salary_min"] == "regex"
