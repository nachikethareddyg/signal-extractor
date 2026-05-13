from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import yaml

from signal_extractor.router import ExtractionRouter


def _score_value(actual: Any, expected: Any) -> tuple[int, int, int]:
    if expected in (None, [], ""):
        return (0, 0, 0)
    if actual == expected:
        return (1, 0, 1)
    if actual in (None, [], ""):
        return (0, 0, 1)
    return (0, 1, 1)


def evaluate_file(path: Path) -> dict[str, float]:
    cases = yaml.safe_load(path.read_text(encoding="utf-8"))["cases"]
    router = ExtractionRouter()
    true_positive = false_positive = expected_positive = 0

    for case in cases:
        response = router.extract(case["input"])
        output = response.posting.model_dump()
        for field, expected in case["expected"].items():
            tp, fp, ep = _score_value(output.get(field), expected)
            true_positive += tp
            false_positive += fp
            expected_positive += ep

    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / expected_positive if expected_positive else 0.0
    return {"precision": precision, "recall": recall, "cases": len(cases)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    print(evaluate_file(args.path))


if __name__ == "__main__":
    main()
