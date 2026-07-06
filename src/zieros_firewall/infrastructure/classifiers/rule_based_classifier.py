from __future__ import annotations

from zieros_firewall.domain.analysis.classifier import Classifier
from zieros_firewall.domain.analysis.entities import AnalysisReport, SchemaProfile
from zieros_firewall.domain.analysis.value_objects import (
    BusinessCategory,
    RegulatoryFlag,
    SensitiveCategory,
    SensitivityLevel,
)

COLUMN_BUSINESS_MAP: dict[str, BusinessCategory] = {
    "cliente": BusinessCategory.CUSTOMERS,
    "customer": BusinessCategory.CUSTOMERS,
    "empleado": BusinessCategory.EMPLOYEES,
    "employee": BusinessCategory.EMPLOYEES,
    "proveedor": BusinessCategory.SUPPLIERS,
    "supplier": BusinessCategory.SUPPLIERS,
    "salario": BusinessCategory.HR,
    "salary": BusinessCategory.HR,
    "nomina": BusinessCategory.HR,
    "factura": BusinessCategory.FINANCIAL,
    "invoice": BusinessCategory.FINANCIAL,
    "contrato": BusinessCategory.CONTRACTS,
    "contract": BusinessCategory.CONTRACTS,
    "producto": BusinessCategory.PRODUCTS,
    "product": BusinessCategory.PRODUCTS,
    "venta": BusinessCategory.SALES,
    "sale": BusinessCategory.SALES,
    "compra": BusinessCategory.PURCHASES,
    "purchase": BusinessCategory.PURCHASES,
}


class RuleBasedClassifier(Classifier):
    def classify(self, schema_profile: SchemaProfile, report: AnalysisReport) -> None:
        report.sensitivity_level = self._determine_sensitivity(report)
        report.business_categories = self._determine_business_categories(schema_profile, report)
        report.regulatory_flags = self._determine_regulatory_flags(report)
        report.classification_rationale = self._build_rationale(report)

    def _determine_sensitivity(self, report: AnalysisReport) -> SensitivityLevel:
        if not report.findings:
            return SensitivityLevel.PUBLIC

        categories = {f.category for f in report.findings}

        if SensitiveCategory.CREDENTIALS in categories:
            return SensitivityLevel.TOP_SECRET
        if SensitiveCategory.SPECIAL_CATEGORY in categories:
            return SensitivityLevel.RESTRICTED

        has_financial = SensitiveCategory.FINANCIAL in categories
        has_pii = SensitiveCategory.PII in categories
        pii_count = sum(1 for f in report.findings if f.category == SensitiveCategory.PII)

        if has_financial and has_pii:
            return SensitivityLevel.RESTRICTED
        if has_pii and pii_count >= 3:
            return SensitivityLevel.RESTRICTED
        if has_pii or has_financial:
            return SensitivityLevel.CONFIDENTIAL
        if SensitiveCategory.BUSINESS_SECRET in categories:
            return SensitivityLevel.CONFIDENTIAL

        return SensitivityLevel.INTERNAL

    def _determine_business_categories(
        self, schema_profile: SchemaProfile, report: AnalysisReport
    ) -> list[BusinessCategory]:
        categories: set[BusinessCategory] = set()
        column_names = list(schema_profile.inferred_types.keys())
        column_names.extend(f.column_name for f in report.findings)

        for col in column_names:
            col_lower = col.lower()
            for keyword, bcat in COLUMN_BUSINESS_MAP.items():
                if keyword in col_lower:
                    categories.add(bcat)
        return list(categories)

    def _determine_regulatory_flags(self, report: AnalysisReport) -> list[RegulatoryFlag]:
        flags: set[RegulatoryFlag] = set()
        has_pii = any(f.category == SensitiveCategory.PII for f in report.findings)
        has_special = any(f.category == SensitiveCategory.SPECIAL_CATEGORY for f in report.findings)
        has_lopd = any(f.lopd_category is not None for f in report.findings)

        if has_pii or has_special:
            flags.add(RegulatoryFlag.RGPD)
        if has_lopd:
            flags.add(RegulatoryFlag.LOPD_GDD)
        if has_special:
            flags.add(RegulatoryFlag.AI_ACT)

        return list(flags)

    def _build_rationale(self, report: AnalysisReport) -> str:
        parts = [f"Sensitivity: {report.sensitivity_level.value}"]
        if report.findings:
            parts.append(f"{report.total_findings} findings across {len(report.findings_by_category)} categories")
        if report.regulatory_flags:
            parts.append(f"Regulatory: {', '.join(f.value for f in report.regulatory_flags)}")
        return ". ".join(parts)
