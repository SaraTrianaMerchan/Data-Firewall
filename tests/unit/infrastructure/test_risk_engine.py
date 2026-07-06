from __future__ import annotations

import uuid

from zieros_firewall.domain.analysis.entities import AnalysisReport, SensitiveDataFinding
from zieros_firewall.domain.analysis.value_objects import (
    Confidence,
    RegulatoryFlag,
    SensitiveCategory,
    SensitiveDataType,
    SensitivityLevel,
)
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel
from zieros_firewall.infrastructure.risk.deterministic_risk_engine import DeterministicRiskEngine


def _finding(
    data_type: SensitiveDataType = SensitiveDataType.PII_DNI,
    category: SensitiveCategory = SensitiveCategory.PII,
) -> SensitiveDataFinding:
    return SensitiveDataFinding(
        asset_id=uuid.uuid4(),
        column_index=0,
        column_name="col",
        data_type=data_type,
        category=category,
        confidence=Confidence(0.9),
        detector_id="test",
    )


def _report(
    findings: list[SensitiveDataFinding] | None = None,
    sensitivity: SensitivityLevel = SensitivityLevel.PUBLIC,
    regulatory: list[RegulatoryFlag] | None = None,
) -> AnalysisReport:
    return AnalysisReport(
        asset_id=uuid.uuid4(),
        execution_id=uuid.uuid4(),
        findings=findings or [],
        sensitivity_level=sensitivity,
        regulatory_flags=regulatory or [],
    )


class TestDeterministicRiskEngine:
    def test_no_findings_low_risk(self) -> None:
        engine = DeterministicRiskEngine()
        result = engine.assess(_report(), uuid.uuid4())
        assert result.overall_risk == RiskLevel.LOW
        assert result.requires_dpia is False

    def test_pii_medium_risk(self) -> None:
        report = _report([_finding()], SensitivityLevel.CONFIDENTIAL)
        result = DeterministicRiskEngine().assess(report, uuid.uuid4())
        assert result.overall_risk == RiskLevel.MEDIUM

    def test_credentials_critical(self) -> None:
        report = _report(
            [_finding(SensitiveDataType.SECRET_API_KEY, SensitiveCategory.CREDENTIALS)],
            SensitivityLevel.TOP_SECRET,
        )
        result = DeterministicRiskEngine().assess(report, uuid.uuid4())
        assert result.overall_risk == RiskLevel.CRITICAL
        assert result.requires_dpia is True

    def test_special_category_requires_dpia(self) -> None:
        report = _report(
            [_finding(SensitiveDataType.PII_DOB, SensitiveCategory.SPECIAL_CATEGORY)],
            SensitivityLevel.RESTRICTED,
        )
        result = DeterministicRiskEngine().assess(report, uuid.uuid4())
        assert result.requires_dpia is True

    def test_regulatory_risks_populated(self) -> None:
        report = _report([_finding()], SensitivityLevel.CONFIDENTIAL)
        result = DeterministicRiskEngine().assess(report, uuid.uuid4())
        assert len(result.regulatory_risks) >= 1
        regs = [r.regulation for r in result.regulatory_risks]
        assert "RGPD" in regs

    def test_rationale_populated(self) -> None:
        report = _report([_finding()], SensitivityLevel.CONFIDENTIAL)
        result = DeterministicRiskEngine().assess(report, uuid.uuid4())
        assert "CONFIDENTIAL" in result.assessment_rationale
