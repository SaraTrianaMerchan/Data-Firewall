from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from zieros_firewall.application.dto.results import AnalyzeAssetResult
from zieros_firewall.domain.ingestion.entities import InformationAsset


class FindingOut(BaseModel):
    column_index: int
    column_name: str
    data_type: str
    category: str
    confidence: float
    occurrence_count: int
    sample_match: str | None
    lopd_category: str | None
    row_indices: list[int]


class ReportOut(BaseModel):
    sensitivity_level: str
    total_findings: int
    findings: list[FindingOut]
    business_categories: list[str]
    regulatory_flags: list[str]
    classification_rationale: str
    detection_duration_ms: int


class RiskFactorOut(BaseModel):
    factor_type: str
    severity: float
    likelihood: float
    description: str


class RegulatoryRiskOut(BaseModel):
    regulation: str
    article: str
    risk_description: str
    severity: str


class RiskOut(BaseModel):
    overall_risk: str
    requires_dpia: bool
    risk_factors: list[RiskFactorOut]
    regulatory_risks: list[RegulatoryRiskOut]
    assessment_rationale: str


class PipelineStepOut(BaseModel):
    step_name: str
    status: str
    duration_ms: int | None


class PipelineOut(BaseModel):
    execution_id: uuid.UUID
    status: str
    duration_ms: int | None
    steps: list[PipelineStepOut]


class AnalyzeResponse(BaseModel):
    asset_id: uuid.UUID
    file_name: str
    file_type: str
    file_hash: str
    status: str
    ingested_at: datetime
    report: ReportOut
    risk: RiskOut
    pipeline: PipelineOut

    @classmethod
    def from_result(cls, result: AnalyzeAssetResult) -> AnalyzeResponse:
        return cls(
            asset_id=result.asset.id,
            file_name=result.asset.file_name,
            file_type=result.asset.file_type.value,
            file_hash=result.asset.file_hash.value,
            status=result.asset.status.value,
            ingested_at=result.asset.ingested_at,
            report=ReportOut(
                sensitivity_level=result.report.sensitivity_level.value,
                total_findings=result.report.total_findings,
                findings=[
                    FindingOut(
                        column_index=f.column_index,
                        column_name=f.column_name,
                        data_type=f.data_type.value,
                        category=f.category.value,
                        confidence=f.confidence.value,
                        occurrence_count=f.occurrence_count,
                        sample_match=f.sample_match,
                        lopd_category=f.lopd_category.value if f.lopd_category else None,
                        row_indices=f.row_indices,
                    )
                    for f in result.report.findings
                ],
                business_categories=[c.value for c in result.report.business_categories],
                regulatory_flags=[f.value for f in result.report.regulatory_flags],
                classification_rationale=result.report.classification_rationale,
                detection_duration_ms=result.report.detection_duration_ms,
            ),
            risk=RiskOut(
                overall_risk=result.risk_assessment.overall_risk.value,
                requires_dpia=result.risk_assessment.requires_dpia,
                risk_factors=[
                    RiskFactorOut(
                        factor_type=f.factor_type,
                        severity=f.severity,
                        likelihood=f.likelihood,
                        description=f.description,
                    )
                    for f in result.risk_assessment.risk_factors
                ],
                regulatory_risks=[
                    RegulatoryRiskOut(
                        regulation=r.regulation,
                        article=r.article,
                        risk_description=r.risk_description,
                        severity=r.severity.value,
                    )
                    for r in result.risk_assessment.regulatory_risks
                ],
                assessment_rationale=result.risk_assessment.assessment_rationale,
            ),
            pipeline=PipelineOut(
                execution_id=result.pipeline.id,
                status=result.pipeline.status.value,
                duration_ms=result.pipeline.duration_ms,
                steps=[
                    PipelineStepOut(
                        step_name=s.step_name,
                        status=s.status.value,
                        duration_ms=s.duration_ms,
                    )
                    for s in result.pipeline.steps_completed
                ],
            ),
        )


class AssetSummaryOut(BaseModel):
    asset_id: uuid.UUID
    file_name: str
    file_type: str
    status: str
    row_count: int | None
    file_size_bytes: int
    ingested_at: datetime
    completed_at: datetime | None

    @classmethod
    def from_asset(cls, asset: InformationAsset) -> AssetSummaryOut:
        return cls(
            asset_id=asset.id,
            file_name=asset.file_name,
            file_type=asset.file_type.value,
            status=asset.status.value,
            row_count=asset.row_count,
            file_size_bytes=asset.file_size_bytes,
            ingested_at=asset.ingested_at,
            completed_at=asset.completed_at,
        )


class ErrorResponse(BaseModel):
    detail: str


def error_payload(detail: str) -> dict[str, Any]:
    return {"detail": detail}
