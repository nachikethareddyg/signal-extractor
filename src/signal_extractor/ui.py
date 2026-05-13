from __future__ import annotations

import json

import streamlit as st

from signal_extractor.router import ExtractionRouter
from signal_extractor.schemas import ExtractionMode


SAMPLE_TEXT = """Senior Machine Learning Engineer
Company: DataWorks
Location: New York, NY or Remote

DataWorks is hiring a Senior ML Engineer to build NLP products with Python,
FastAPI, AWS, Docker, SQL, and Kubernetes. The role is remote-friendly with
quarterly team meetings. Minimum 5 years of experience required.
Compensation range: $145,000-$185,000 USD. Preferred: React and TypeScript.
"""


def _badge(method: str) -> str:
    return f"`{method}`"


def main() -> None:
    st.set_page_config(page_title="signal-extractor", layout="wide")
    st.title("signal-extractor")
    st.caption("Cost-aware structured extraction for job postings.")

    text = st.text_area("Job description", value=SAMPLE_TEXT, height=280)
    mode = st.segmented_control(
        "Mode",
        options=[ExtractionMode.ROUTED.value, ExtractionMode.COMPARE.value, ExtractionMode.LLM_ONLY.value],
        default=ExtractionMode.ROUTED.value,
    )

    if st.button("Extract", type="primary"):
        response = ExtractionRouter().extract(text, mode)
        posting = response.posting
        left, right = st.columns([2, 1])

        with left:
            st.subheader("Structured JSON")
            st.json(json.loads(posting.model_dump_json()))

        with right:
            st.subheader("Methods")
            for field, method in posting.extraction_method.items():
                st.write(f"{field}: {_badge(method)}")
            st.metric("Estimated LLM cost", f"${posting.estimated_cost_usd:.6f}")
            if posting.requires_human_review:
                st.warning("Low-confidence fields present; human review recommended.")

        if response.comparison:
            st.subheader("Method Comparison")
            c1, c2, c3 = st.columns(3)
            c1.json(response.comparison.regex)
            c2.json(response.comparison.spacy)
            c3.json(response.comparison.llm)


if __name__ == "__main__":
    main()
