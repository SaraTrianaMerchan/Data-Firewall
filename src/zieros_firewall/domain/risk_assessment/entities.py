from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel
from zieros_firewall.domain.shared.entity import Entity


@dataclass
class RiskFactor:
    factor_type: str
    severity: float
    likelihood: float
    description: str

    @property
    def risk_score(self) -> float:
        return self.severity * self.likelihood


@dataclass
class RegulatoryRisk:
    regulation: str
    article: str
    risk_description: str
    severity: RiskLevel


class RiskAssessment(Entity):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
        execution_id: uuid.UUID,
        overall_risk: RiskLevel = RiskLevel.LOW,
        risk_factors: list[RiskFactor] | None = None,
        regulatory_risks: list[RegulatoryRisk] | None = None,
        requires_dpia: bool = False,
        assessment_rationale: str = "",
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.execution_id = execution_id
        self.overall_risk = overall_risk
        self.risk_factors = risk_factors or []
        self.regulatory_risks = regulatory_risks or []
        self.requires_dpia = requires_dpia
        self.assessment_rationale = assessment_rationale
        self.assessed_at = datetime.now(UTC)
