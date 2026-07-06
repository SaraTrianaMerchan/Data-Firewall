from __future__ import annotations

import uuid

import pytest

from zieros_firewall.domain.analysis.entities import AnalysisReport, SensitiveDataFinding
from zieros_firewall.domain.analysis.value_objects import (
    BusinessCategory,
    Confidence,
    RegulatoryFlag,
    SensitiveCategory,
    SensitiveDataType,
    SensitivityLevel,
)


class TestConfidence:
    def test_valid_range(self) -> None:
        assert Confidence(0.0).value == 0.0
        assert Confidence(1.0).value == 1.0

    def test_below_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="between 0.0 and 1.0"):
            Confidence(-0.1)

    def test_above_one_raises(self) -> None:
        with pytest.raises(ValueError, match="between 0.0 and 1.0"):
            Confidence(1.1)


class TestSensitiveDataFinding:
    def _make_finding(self, **kwargs) -> SensitiveDataFinding:
        defaults = {
            "asset_id": uuid.uuid4(),
            "column_index": 0,
            "column_name": "email",
            "data_type": SensitiveDataType.PII_EMAIL,
            "category": SensitiveCategory.PII,
            "confidence": Confidence(0.9),
            "detector_id": "regex",
        }
        defaults.update(kwargs)
        return SensitiveDataFinding(**defaults)

    def test_creation(self) -> None:
        f = self._make_finding()
        assert f.occurrence_count == 1
        assert f.row_indices == []
        assert f.detected_at is not None

    def test_lopd_category(self) -> None:
        from zieros_firewall.domain.analysis.value_objects import LOPDCategory

        f = self._make_finding(lopd_category=LOPDCategory.SPECIAL_CATEGORY)
        assert f.lopd_category == LOPDCategory.SPECIAL_CATEGORY


class TestAnalysisReport:
    def _make_report(self, findings=None) -> AnalysisReport:
        asset_id = uuid.uuid4()
        if findings is None:
            findings = [
                SensitiveDataFinding(
                    asset_id=asset_id,
                    column_index=0,
                    column_name="dni",
                    data_type=SensitiveDataType.PII_DNI,
                    category=SensitiveCategory.PII,
                    confidence=Confidence(0.95),
                    detector_id="regex",
                    occurrence_count=5,
                ),
                SensitiveDataFinding(
                    asset_id=asset_id,
                    column_index=1,
                    column_name="iban",
                    data_type=SensitiveDataType.FINANCIAL_IBAN,
                    category=SensitiveCategory.FINANCIAL,
                    confidence=Confidence(0.8),
                    detector_id="regex",
                ),
            ]
        return AnalysisReport(
            asset_id=asset_id,
            execution_id=uuid.uuid4(),
            findings=findings,
            sensitivity_level=SensitivityLevel.CONFIDENTIAL,
            business_categories=[BusinessCategory.CUSTOMERS],
            regulatory_flags=[RegulatoryFlag.RGPD, RegulatoryFlag.LOPD_GDD],
            detectors_used=["regex"],
            detection_duration_ms=200,
        )

    def test_total_findings(self) -> None:
        report = self._make_report()
        assert report.total_findings == 2

    def test_findings_by_category(self) -> None:
        report = self._make_report()
        by_cat = report.findings_by_category
        assert by_cat[SensitiveCategory.PII] == 1
        assert by_cat[SensitiveCategory.FINANCIAL] == 1

    def test_findings_by_type(self) -> None:
        report = self._make_report()
        by_type = report.findings_by_type
        assert SensitiveDataType.PII_DNI in by_type
        assert SensitiveDataType.FINANCIAL_IBAN in by_type

    def test_risk_summary(self) -> None:
        report = self._make_report()
        summary = report.risk_summary
        assert summary.total_findings == 2
        assert summary.has_credentials is False
        assert summary.pii_column_count == 1

    def test_risk_summary_empty(self) -> None:
        report = self._make_report(findings=[])
        summary = report.risk_summary
        assert summary.total_findings == 0
        assert summary.highest_category is None

    def test_emit_analyzed(self) -> None:
        report = self._make_report()
        event = report.emit_analyzed()
        assert event.findings_count == 2
        assert event.sensitivity_level == "CONFIDENTIAL"
