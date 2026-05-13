# Lessons from building signal-extractor

## What Surprised Me

Regex is still the best first move for salary. It misses creative wording, but
when it matches a clean range it is fast, cheap, and precise.

spaCy's pretrained NER needs guardrails. It can confuse framework names,
seniority phrases, and organizations. The extractor includes a false-positive
list and explicit `Company:` / `Location:` patterns because production systems
usually need this kind of humble cleanup layer.

## What Did Not Work

One-shot LLM extraction without a schema is too brittle. The current extractor
uses OpenAI structured outputs when an API key is present and a local heuristic
fallback when it is not, so tests and demos stay deterministic.

LLM confidence is useful for debugging but not reliable enough as a routing
decision by itself. The router flags low-confidence fields for human review
instead of trusting them blindly.

## Failure Cases

- Compensation listed as "competitive", "DOE", or equity-only.
- Non-USD salary formats.
- Non-English job titles.
- Skills whose names are ordinary words, such as Spark.
- Hybrid jobs where the office location and remote policy are described in
  separate sections.

## What I Would Add Next

- A persisted eval table that stores source text, output, method, and prompt version.
- A verifier mode that asks the LLM to check regex/spaCy outputs.
- A fine-tuned entity model for company and location extraction.
- A larger 50-JD anonymized benchmark with per-field precision and recall.
