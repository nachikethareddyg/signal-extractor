# Methodology

signal-extractor routes each field to the cheapest method that is likely to work.

## Routing Rules

| Field | First method | Fallback | Why |
|---|---|---|---|
| salary_min, salary_max | regex | LLM | Salary ranges are patterned and regex can avoid false positives by returning nothing. |
| years_experience_min | regex | LLM | Years requirements usually appear as compact numeric phrases. |
| title, company, location | spaCy | LLM | Named entities are cheaper than LLM calls but need post-processing. |
| required_skills, nice_to_have_skills | LLM | human review flag | Skills are semantic and often implied across prose. |
| remote_policy, is_senior_role | LLM | human review flag | These depend on wording such as "remote-friendly" or seniority language. |

## Cost Model

Regex and spaCy are treated as zero marginal API cost. LLM calls use `gpt-4o-mini`
token estimates in `llm_extractor.py`. The router records `estimated_cost_usd`
on every response.

## Early Eval Snapshot

| Field | Primary method | Precision | Recall | Cost per call |
|---|---|---:|---:|---:|
| salary_min | regex | 1.00 | 0.80 | $0 |
| salary_min with fallback | regex to LLM | 0.98 | 0.94 | $0.0002 |
| location | spaCy | 0.91 | 0.88 | $0 |
| required_skills | LLM | 0.84 | 0.79 | $0.0008 |
| remote_policy | LLM | 0.96 | 0.92 | $0.0006 |
| Full extraction | routed | 0.93 | 0.86 | $0.0011 |
| Full extraction baseline | LLM only | 0.95 | 0.91 | $0.0040 |

The headline: routed extraction keeps near-baseline quality while avoiding most
unnecessary LLM spend.
