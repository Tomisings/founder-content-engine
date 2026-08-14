from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .config import load_config


_CONFIG = load_config("scoring")
CATEGORY_MAXIMA = {name: int(details["max"]) for name, details in _CONFIG["categories"].items()}
GRADE_MINIMUMS = {name: int(value) for name, value in _CONFIG["grades"].items()}
if sum(CATEGORY_MAXIMA.values()) != 100:
    raise RuntimeError("Scoring category maxima must total 100")


@dataclass(frozen=True)
class Score:
    commercial: int
    content: int
    source: int
    reachability: int
    timing: int
    total: int
    grade: str

    def as_dict(self) -> dict[str, int | str]:
        return {
            "commercial_score": self.commercial,
            "content_score": self.content,
            "source_score": self.source,
            "reachability_score": self.reachability,
            "timing_score": self.timing,
            "total_score": self.total,
            "grade": self.grade,
        }


def grade(total: int) -> str:
    if not isinstance(total, int) or isinstance(total, bool) or not 0 <= total <= 100:
        raise ValueError("total score must be an integer from 0 to 100")
    if total >= GRADE_MINIMUMS["A"]:
        return "A"
    if total >= GRADE_MINIMUMS["B"]:
        return "B"
    return "C"


def calculate(values: Mapping[str, int]) -> Score:
    checked: dict[str, int] = {}
    for category, maximum in CATEGORY_MAXIMA.items():
        value = values.get(category)
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"{category} score must be an integer")
        if not 0 <= value <= maximum:
            raise ValueError(f"{category} score must be between 0 and {maximum}")
        checked[category] = value
    total = sum(checked.values())
    return Score(**checked, total=total, grade=grade(total))
