from __future__ import annotations

import uuid

import pytest

from zieros_firewall.domain.risk_assessment.entities import (
    RegulatoryRisk,
    RiskAssessment,
    RiskFactor,
)
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel


class TestRiskFactor:
    def test_risk_score(self) -> None:
        factor = RiskFactor(
            factor_type="pii_exposure",
            severity=0.8,
            likelihood=0.5,
            description="PII found",
        )
        assert factor.risk_score == pytest.approx(0.4)


class TestRiskAssessment:
    def test_creation_defaults(self) -> None:
        ra = RiskAssessment(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
        )
        assert ra.overall_risk == RiskLevel.LOW
        assert ra.risk_factors == []
        assert ra.regulatory_risks == []
        assert ra.requires_dpia is False

    def test_with_factors(self) -> None:
        factor = RiskFactor("pii", 0.9, 0.7, "PII in customer data")
        reg = RegulatoryRisk("RGPD", "Art. 35", "DPIA required", RiskLevel.HIGH)
        ra = RiskAssessment(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            overall_risk=RiskLevel.HIGH,
            risk_factors=[factor],
            regulatory_risks=[reg],
            requires_dpia=True,
        )
        assert ra.overall_risk == RiskLevel.HIGH
        assert len(ra.risk_factors) == 1
        assert ra.risk_factors[0].risk_score == pytest.approx(0.63)
        assert ra.requires_dpia is True
