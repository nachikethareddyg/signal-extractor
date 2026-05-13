from __future__ import annotations

from fastapi import FastAPI, Query

from signal_extractor.router import ExtractionRouter
from signal_extractor.schemas import ExtractRequest, ExtractResponse, ExtractionMode

app = FastAPI(title="signal-extractor", version="0.1.0")
router = ExtractionRouter()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract", response_model=ExtractResponse)
def extract_posting(
    request: ExtractRequest,
    mode: ExtractionMode | None = Query(default=None),
) -> ExtractResponse:
    return router.extract(request.text, mode or request.mode)
