from __future__ import annotations

import uuid

from zieros_firewall.application.ports.risk_engine import RiskEngine
from zieros_firewall.domain.analysis.entities import AnalysisReport
from zieros_firewall.domain.analysis.value_objects import (
    RegulatoryFlag,
    SensitiveCategory,
    SensitivityLevel,
)
from zieros_firewall.domain.risk_assessment.entities import (
    RegulatoryRisk,
    RiskAssessment,
    RiskFactor,
)
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel

SENSITIVITY_RISK: dict[SensitivityLevel, RiskLevel] = {
    SensitivityLevel.PUBLIC: RiskLevel.LOW,
    SensitivityLevel.INTERNAL: RiskLevel.LOW,
    SensitivityLevel.CONFIDENTIAL: RiskLevel.MEDIUM,
    SensitivityLevel.RESTRICTED: RiskLevel.HIGH,
    SensitivityLevel.TOP_SECRET: RiskLevel.CRITICAL,
}

RISK_ORDER = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]


class DeterministicRiskEngine(RiskEngine):
    def assess(
        self,
        report: AnalysisReport,
        execution_id: uuid.UUID,
    ) -> RiskAssessment:
        factors = self._compute_factors(report)
        regulatory = self._compute_regulatory_risks(report)
        overall = self._compute_overall(report, factors)
        requires_dpia = self._requires_dpia(report, overall)

        rationale_parts = [f"Sensitivity={report.sensitivity_level.value}"]
        rationale_parts.append(f"Findings={report.total_findings}")
        rationale_parts.append(f"Risk={overall.value}")
        if requires_dpia:
            rationale_parts.append("DPIA required")

        return RiskAssessment(
            asset_id=report.asset_id,
            execution_id=execution_id,
            overall_risk=overall,
            risk_factors=factors,
            regulatory_risks=regulatory,
            requires_dpia=requires_dpia,
            assessment_rationale="; ".join(rationale_parts),
        )

    def _compute_factors(self, report: AnalysisReport) -> list[RiskFactor]:
        factors: list[RiskFactor] = []
        summary = report.risk_summary

        if summary.pii_column_count > 0:
            severity = min(0.3 + summary.pii_column_count * 0.15, 1.0)
            factors.append(
                RiskFactor("pii_exposure", severity, 0.9, f"{summary.pii_column_count} PII columns detected")
            )

        if summary.has_credentials:
            factors.append(RiskFactor("credentials_exposure", 1.0, 0.95, "Credentials found in data"))

        if summary.has_special_categories:
            factors.append(RiskFactor("special_category_data", 0.95, 0.9, "RGPD/LOPD special category data detected"))

        financial_count = sum(1 for f in report.findings if f.category == SensitiveCategory.FINANCIAL)
        if financial_count > 0:
            factors.append(
                RiskFactor("financial_data", min(0.5 + financial_count * 0.1, 1.0), 0.85, "Financial data detected")
            )

        return factors

    def _compute_regulatory_risks(self, report: AnalysisReport) -> list[RegulatoryRisk]:
        risks: list[RegulatoryRisk] = []
        has_pii = any(f.category == SensitiveCategory.PII for f in report.findings)
        has_special = any(f.category == SensitiveCategory.SPECIAL_CATEGORY for f in report.findings)

        if has_pii:
            risks.append(RegulatoryRisk("RGPD", "Art. 5-6", "PII processing requires legal basis", RiskLevel.MEDIUM))
            risks.append(RegulatoryRisk("LOPD-GDD", "Art. 5-6", "Datos personales bajo LOPD-GDD", RiskLevel.MEDIUM))

        if has_special:
            risks.append(
                RegulatoryRisk(
                    "RGPD", "Art. 9", "Special category data - processing generally prohibited", RiskLevel.HIGH
                )
            )
            risks.append(RegulatoryRisk("LOPD-GDD", "Art. 9", "Datos especialmente protegidos", RiskLevel.HIGH))

        if RegulatoryFlag.AI_ACT in report.regulatory_flags:
            risks.append(
                RegulatoryRisk("AI Act", "Art. 10", "High-risk AI data governance requirements", RiskLevel.MEDIUM)
            )

        return risks

    def _compute_overall(self, report: AnalysisReport, factors: list[RiskFactor]) -> RiskLevel:
        base_risk = SENSITIVITY_RISK.get(report.sensitivity_level, RiskLevel.LOW)

        if not factors:
            return base_risk

        max_factor_score = max(f.risk_score for f in factors)
        if max_factor_score >= 0.9:
            factor_risk = RiskLevel.CRITICAL
        elif max_factor_score >= 0.6:
            factor_risk = RiskLevel.HIGH
        elif max_factor_score >= 0.3:
            factor_risk = RiskLevel.MEDIUM
        else:
            factor_risk = RiskLevel.LOW

        return max(base_risk, factor_risk, key=lambda r: RISK_ORDER.index(r))

    def _requires_dpia(self, report: AnalysisReport, overall: RiskLevel) -> bool:
        if overall in (RiskLevel.HIGH, RiskLevel.CRITICAL):
            return True
        if any(f.category == SensitiveCategory.SPECIAL_CATEGORY for f in report.findings):
            return True
        return report.total_findings >= 5 and any(f.category == SensitiveCategory.PII for f in report.findings)
