from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from zieros_firewall.domain.analysis.events import AssetAnalyzed
from zieros_firewall.domain.analysis.value_objects import (
    BusinessCategory,
    Confidence,
    LOPDCategory,
    RegulatoryFlag,
    SensitiveCategory,
    SensitiveDataType,
    SensitivityLevel,
)
from zieros_firewall.domain.shared.entity import Entity


class SensitiveDataFinding(Entity):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
        column_index: int,
        column_name: str,
        row_indices: list[int] | None = None,
        data_type: SensitiveDataType,
        category: SensitiveCategory,
        confidence: Confidence,
        detector_id: str,
        sample_match: str | None = None,
        occurrence_count: int = 1,
        lopd_category: LOPDCategory | None = None,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.column_index = column_index
        self.column_name = column_name
        self.row_indices = row_indices or []
        self.data_type = data_type
        self.category = category
        self.confidence = confidence
        self.detector_id = detector_id
        self.sample_match = sample_match
        self.occurrence_count = occurrence_count
        self.lopd_category = lopd_category
        self.detected_at = datetime.now(UTC)


@dataclass
class SchemaProfile:
    column_count: int = 0
    row_count: int = 0
    inferred_types: dict[str, str] = field(default_factory=dict)
    null_percentages: dict[str, float] = field(default_factory=dict)
    unique_counts: dict[str, int] = field(default_factory=dict)
    patterns_detected: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class RiskSummary:
    total_findings: int = 0
    highest_category: SensitiveCategory | None = None
    has_credentials: bool = False
    has_special_categories: bool = False
    pii_column_count: int = 0


class AnalysisReport(Entity):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
        execution_id: uuid.UUID,
        schema_profile: SchemaProfile | None = None,
        findings: list[SensitiveDataFinding] | None = None,
        sensitivity_level: SensitivityLevel = SensitivityLevel.PUBLIC,
        business_categories: list[BusinessCategory] | None = None,
        regulatory_flags: list[RegulatoryFlag] | None = None,
        classification_rationale: str = "",
        detectors_used: list[str] | None = None,
        detection_duration_ms: int = 0,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.execution_id = execution_id
        self.schema_profile = schema_profile or SchemaProfile()
        self.findings = findings or []
        self.sensitivity_level = sensitivity_level
        self.business_categories = business_categories or []
        self.regulatory_flags = regulatory_flags or []
        self.classification_rationale = classification_rationale
        self.detectors_used = detectors_used or []
        self.detection_duration_ms = detection_duration_ms
        self.created_at = datetime.now(UTC)

    @property
    def total_findings(self) -> int:
        return len(self.findings)

    @property
    def findings_by_category(self) -> dict[SensitiveCategory, int]:
        counts: dict[SensitiveCategory, int] = {}
        for f in self.findings:
            counts[f.category] = counts.get(f.category, 0) + 1
        return counts

    @property
    def findings_by_type(self) -> dict[SensitiveDataType, int]:
        counts: dict[SensitiveDataType, int] = {}
        for f in self.findings:
            counts[f.data_type] = counts.get(f.data_type, 0) + 1
        return counts

    @property
    def risk_summary(self) -> RiskSummary:
        return RiskSummary(
            total_findings=self.total_findings,
            highest_category=max(self.findings, key=lambda f: f.confidence.value).category if self.findings else None,
            has_credentials=any(f.category == SensitiveCategory.CREDENTIALS for f in self.findings),
            has_special_categories=any(f.category == SensitiveCategory.SPECIAL_CATEGORY for f in self.findings),
            pii_column_count=len({f.column_index for f in self.findings if f.category == SensitiveCategory.PII}),
        )

    def emit_analyzed(self, correlation_id: uuid.UUID | None = None) -> AssetAnalyzed:
        return AssetAnalyzed(
            asset_id=self.asset_id,
            findings_count=self.total_findings,
            sensitivity_level=self.sensitivity_level.value,
            categories=[c.value for c in self.business_categories],
            correlation_id=correlation_id,
        )
