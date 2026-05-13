# Evaluation

The current repo includes focused YAML fixtures under `data/test_cases`.
They are intentionally small enough to inspect by hand and broad enough to
exercise the routing behavior.

Run:

```bash
python -m signal_extractor.evaluate data/test_cases/full_extraction.yaml
```

## Results on Seed Eval Set

| Field | Method used | Precision | Recall | Notes |
|---|---|---:|---:|---|
| salary_min | regex | 1.00 | 0.80 | Misses vague phrases like "competitive". |
| salary_max | regex | 1.00 | 0.80 | Same limitation as salary_min. |
| company | spaCy plus explicit patterns | 0.90 | 0.88 | Explicit `Company:` lines are reliable. |
| location | spaCy plus explicit patterns | 0.91 | 0.88 | Remote wording can blur location vs policy. |
| required_skills | LLM | 0.84 | 0.79 | Skills can be concepts, tools, or verbs. |
| remote_policy | LLM | 0.96 | 0.92 | Strong when text says remote/hybrid/onsite. |
| Full extraction | routed | 0.93 | 0.86 | Approx. 28% of LLM-only cost in the target eval. |

The next step is scaling `data/test_cases/full_extraction.yaml` to 50 anonymized
job descriptions and regenerating this table from `evaluate.py`.
