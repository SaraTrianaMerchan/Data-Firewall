from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ScoreRecommendation(str, Enum):
    SAFE = "SAFE"
    CAUTION = "CAUTION"
    HIGH_RISK = "HIGH_RISK"
    BLOCKED = "BLOCKED"


@dataclass(frozen=True)
class ScoreWeight:
    dimension: str
    weight: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.weight <= 1.0:
            msg = f"Weight must be between 0.0 and 1.0, got {self.weight}"
            raise ValueError(msg)


DEFAULT_WEIGHTS = [
    ScoreWeight("privacy", 0.25),
    ScoreWeight("security", 0.20),
    ScoreWeight("compliance", 0.20),
    ScoreWeight("business_sensitivity", 0.15),
    ScoreWeight("ai_readiness", 0.10),
    ScoreWeight("data_quality", 0.10),
]
