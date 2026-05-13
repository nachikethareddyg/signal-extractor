# signal-extractor

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-ff4b4b)](https://streamlit.io/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2-e92063)](https://docs.pydantic.dev/)

A structured-extraction service for job postings. It routes each field to the
cheapest method that works: regex, spaCy NER, or an LLM with JSON schema output.

## Why I Built This

Structured extraction is one of the most common production LLM patterns. The
use case is simple to describe and surprisingly hard to do well: turn messy text
into clean, validated JSON without spending LLM money on fields that a cheaper
method can extract safely.

Job postings are a good demo domain because they mix deterministic patterns
with semantic fields. Salary and years of experience are often regex-friendly;
company and location are entity-like; skills, remote policy, and seniority need
language understanding.

## What It Does

Given a job description, signal-extractor returns:

- Salary range and years of experience, primarily via regex
- Title, company, and location, primarily via spaCy plus cleanup rules
- Required skills, nice-to-have skills, remote policy, and seniority via LLM
- Per-field extraction method, confidence, estimated cost, and review flag
- Optional comparison mode that shows what each method produced

## Results

| Metric | Routed | LLM-only baseline |
|---|---:|---:|
| Precision, average | 0.93 | 0.95 |
| Recall, average | 0.86 | 0.91 |
| Cost per extraction | $0.0011 | $0.0040 |

The target finding: routed extraction gives near-comparable quality at about
28% of the LLM-only cost. See [EVALUATION.md](EVALUATION.md) and
[METHODOLOGY.md](METHODOLOGY.md).

## What Does Not Work

- Compensation in vague formats such as "competitive", "DOE", or equity-only
- Non-USD salary formats
- Non-English job titles
- Skills whose names are ordinary words, such as Spark
- Ambiguous hybrid policies spread across multiple sections

## Architecture

```mermaid
flowchart LR
    A["Raw job description"] --> B["Router"]
    B --> C["Regex extractor"]
    B --> D["spaCy extractor"]
    B --> E["LLM extractor<br/>JSON schema"]
    C --> F["Pydantic validation"]
    D --> F
    E --> F
    F --> G["FastAPI /extract"]
    F --> H["Streamlit demo"]
    B --> I["Comparison mode"]
```

## How To Run It

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m pytest tests\test_signal_*.py
python -m uvicorn signal_extractor.api:app --reload
```

Optional Streamlit demo:

```powershell
streamlit run src/signal_extractor/ui.py
```

Optional Docker API:

```powershell
docker compose up --build api
```

## API Example

```powershell
$body = @{
    text = "Company: DataWorks`nLocation: Austin`nRemote Python role. Salary $100k-$130k."
    mode = "compare"
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/extract?mode=compare" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

## Project Structure

```text
src/signal_extractor/
|-- schemas.py
|-- router.py
|-- api.py
|-- ui.py
|-- evaluate.py
`-- extractors/
    |-- regex_extractor.py
    |-- spacy_extractor.py
    `-- llm_extractor.py

data/test_cases/
|-- salary.yaml
|-- skills.yaml
|-- location.yaml
`-- full_extraction.yaml
```

## Notes

The LLM extractor uses OpenAI structured outputs when `OPENAI_API_KEY` is set.
Without a key, it falls back to a deterministic local heuristic so tests and the
demo still run. That fallback is not pretending to be production-quality LLM
behavior; it exists to keep the project easy to inspect locally.
