from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from zieros_firewall.domain.shared.entity import Entity
from zieros_firewall.domain.trust.value_objects import DEFAULT_WEIGHTS, ScoreRecommendation, ScoreWeight


@dataclass
class ScoreDimension:
    name: str
    score: float
    weight: float
    details: str = ""

    @property
    def weighted_score(self) -> float:
        return self.score * self.weight


class TrustScore(Entity):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
        execution_id: uuid.UUID,
        privacy_score: float = 100.0,
        security_score: float = 100.0,
        compliance_score: float = 100.0,
        business_sensitivity_score: float = 100.0,
        ai_readiness_score: float = 100.0,
        data_quality_score: float = 100.0,
        weights: list[ScoreWeight] | None = None,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.execution_id = execution_id
        self.privacy_score = privacy_score
        self.security_score = security_score
        self.compliance_score = compliance_score
        self.business_sensitivity_score = business_sensitivity_score
        self.ai_readiness_score = ai_readiness_score
        self.data_quality_score = data_quality_score
        self.weights = weights or list(DEFAULT_WEIGHTS)
        self.calculated_at = datetime.now(UTC)

    @property
    def dimensions(self) -> list[ScoreDimension]:
        scores = {
            "privacy": self.privacy_score,
            "security": self.security_score,
            "compliance": self.compliance_score,
            "business_sensitivity": self.business_sensitivity_score,
            "ai_readiness": self.ai_readiness_score,
            "data_quality": self.data_quality_score,
        }
        return [
            ScoreDimension(name=w.dimension, score=scores.get(w.dimension, 0), weight=w.weight) for w in self.weights
        ]

    @property
    def overall_score(self) -> float:
        return sum(d.weighted_score for d in self.dimensions)

    @property
    def recommendation(self) -> ScoreRecommendation:
        score = self.overall_score
        if score >= 80:
            return ScoreRecommendation.SAFE
        if score >= 60:
            return ScoreRecommendation.CAUTION
        if score >= 30:
            return ScoreRecommendation.HIGH_RISK
        return ScoreRecommendation.BLOCKED
