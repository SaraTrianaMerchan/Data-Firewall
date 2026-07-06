from __future__ import annotations

import uuid

from zieros_firewall.domain.analysis.entities import AnalysisReport, SchemaProfile, SensitiveDataFinding
from zieros_firewall.domain.analysis.value_objects import (
    BusinessCategory,
    Confidence,
    RegulatoryFlag,
    SensitiveCategory,
    SensitiveDataType,
    SensitivityLevel,
)
from zieros_firewall.infrastructure.classifiers.rule_based_classifier import RuleBasedClassifier


def _make_finding(
    data_type: SensitiveDataType = SensitiveDataType.PII_DNI,
    category: SensitiveCategory = SensitiveCategory.PII,
    **kwargs: object,
) -> SensitiveDataFinding:
    return SensitiveDataFinding(
        asset_id=uuid.uuid4(),
        column_index=0,
        column_name="col",
        data_type=data_type,
        category=category,
        confidence=Confidence(0.9),
        detector_id="test",
        **kwargs,  # type: ignore[arg-type]
    )


def _make_report(findings: list[SensitiveDataFinding] | None = None) -> AnalysisReport:
    return AnalysisReport(
        asset_id=uuid.uuid4(),
        execution_id=uuid.uuid4(),
        findings=findings or [],
    )


class TestRuleBasedClassifier:
    def test_no_findings_is_public(self) -> None:
        report = _make_report()
        RuleBasedClassifier().classify(SchemaProfile(), report)
        assert report.sensitivity_level == SensitivityLevel.PUBLIC

    def test_pii_is_confidential(self) -> None:
        report = _make_report([_make_finding()])
        RuleBasedClassifier().classify(SchemaProfile(), report)
        assert report.sensitivity_level == SensitivityLevel.CONFIDENTIAL

    def test_credentials_is_top_secret(self) -> None:
        report = _make_report(
            [
                _make_finding(SensitiveDataType.SECRET_API_KEY, SensitiveCategory.CREDENTIALS),
            ]
        )
        RuleBasedClassifier().classify(SchemaProfile(), report)
        assert report.sensitivity_level == SensitivityLevel.TOP_SECRET

    def test_special_category_is_restricted(self) -> None:
        report = _make_report(
            [
                _make_finding(SensitiveDataType.PII_DOB, SensitiveCategory.SPECIAL_CATEGORY),
            ]
        )
        RuleBasedClassifier().classify(SchemaProfile(), report)
        assert report.sensitivity_level == SensitivityLevel.RESTRICTED

    def test_pii_plus_financial_is_restricted(self) -> None:
        report = _make_report(
            [
                _make_finding(SensitiveDataType.PII_DNI, SensitiveCategory.PII),
                _make_finding(SensitiveDataType.FINANCIAL_IBAN, SensitiveCategory.FINANCIAL),
            ]
        )
        RuleBasedClassifier().classify(SchemaProfile(), report)
        assert report.sensitivity_level == SensitivityLevel.RESTRICTED

    def test_regulatory_flags_rgpd_lopd(self) -> None:
        from zieros_firewall.domain.analysis.value_objects import LOPDCategory

        report = _make_report(
            [
                _make_finding(lopd_category=LOPDCategory.BASIC_PII),
            ]
        )
        RuleBasedClassifier().classify(SchemaProfile(), report)
        assert RegulatoryFlag.RGPD in report.regulatory_flags
        assert RegulatoryFlag.LOPD_GDD in report.regulatory_flags

    def test_business_category_from_column_names(self) -> None:
        schema = SchemaProfile(inferred_types={"nombre_cliente": "string", "email_empleado": "string"})
        report = _make_report()
        RuleBasedClassifier().classify(schema, report)
        assert BusinessCategory.CUSTOMERS in report.business_categories
        assert BusinessCategory.EMPLOYEES in report.business_categories

    def test_rationale_populated(self) -> None:
        report = _make_report([_make_finding()])
        RuleBasedClassifier().classify(SchemaProfile(), report)
        assert report.classification_rationale != ""
        assert "CONFIDENTIAL" in report.classification_rationale
