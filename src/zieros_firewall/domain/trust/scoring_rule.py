from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class DimensionScore:
    dimension: str
    score: float
    explanation: str


class ScoringRule(ABC):
    @property
    @abstractmethod
    def dimension(self) -> str: ...

    @abstractmethod
    def calculate(
        self,
        analysis_report: object,
        risk_assessment: object,
        protections_applied: list[object],
    ) -> DimensionScore: ...

    @abstractmethod
    def explain(self) -> str: ...
