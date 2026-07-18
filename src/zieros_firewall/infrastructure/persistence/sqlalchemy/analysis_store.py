from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import select

from zieros_firewall.application.dto.results import AnalyzeAssetResult

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from zieros_firewall.application.ports.analysis_store import AnalysisResultStore
from zieros_firewall.domain.analysis.entities import AnalysisReport, SchemaProfile, SensitiveDataFinding
from zieros_firewall.domain.analysis.value_objects import (
    BusinessCategory,
    Confidence,
    LOPDCategory,
    RegulatoryFlag,
    SensitiveCategory,
    SensitiveDataType,
    SensitivityLevel,
)
from zieros_firewall.domain.ingestion.entities import InformationAsset
from zieros_firewall.domain.ingestion.value_objects import AssetStatus, FileType, SHA256Hash
from zieros_firewall.domain.pipeline.entities import PipelineExecution, PipelineStep
from zieros_firewall.domain.pipeline.value_objects import ExecutionStatus, StepStatus
from zieros_firewall.domain.risk_assessment.entities import RegulatoryRisk, RiskAssessment, RiskFactor
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel
from zieros_firewall.infrastructure.persistence.sqlalchemy.models import (
    AnalysisReportModel,
    InformationAssetModel,
    PipelineExecutionModel,
    RiskAssessmentModel,
    SensitiveDataFindingModel,
)


class SqlAlchemyAnalysisStore(AnalysisResultStore):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def save(self, result: AnalyzeAssetResult) -> None:
        async with self._session_factory() as session, session.begin():
            session.add(_asset_to_model(result.asset))
            session.add(_report_to_model(result.report))
            for finding in result.report.findings:
                session.add(_finding_to_model(finding, result.report.id))
            session.add(_risk_to_model(result.risk_assessment))
            session.add(_pipeline_to_model(result.pipeline))

    async def get_result(self, asset_id: uuid.UUID) -> AnalyzeAssetResult | None:
        async with self._session_factory() as session:
            asset_row = await session.get(InformationAssetModel, asset_id)
            if asset_row is None:
                return None

            report_row = (
                await session.execute(select(AnalysisReportModel).where(AnalysisReportModel.asset_id == asset_id))
            ).scalar_one_or_none()
            risk_row = (
                await session.execute(select(RiskAssessmentModel).where(RiskAssessmentModel.asset_id == asset_id))
            ).scalar_one_or_none()
            pipeline_row = (
                await session.execute(select(PipelineExecutionModel).where(PipelineExecutionModel.asset_id == asset_id))
            ).scalar_one_or_none()
            if report_row is None or risk_row is None or pipeline_row is None:
                return None

            finding_rows = (
                (
                    await session.execute(
                        select(SensitiveDataFindingModel)
                        .where(SensitiveDataFindingModel.report_id == report_row.id)
                        .order_by(SensitiveDataFindingModel.column_index)
                    )
                )
                .scalars()
                .all()
            )

        return AnalyzeAssetResult(
            asset=_asset_to_domain(asset_row),
            report=_report_to_domain(report_row, list(finding_rows)),
            risk_assessment=_risk_to_domain(risk_row),
            pipeline=_pipeline_to_domain(pipeline_row),
        )

    async def list_assets(self, *, limit: int = 50, offset: int = 0) -> list[InformationAsset]:
        async with self._session_factory() as session:
            rows = (
                (
                    await session.execute(
                        select(InformationAssetModel)
                        .order_by(InformationAssetModel.ingested_at.desc())
                        .limit(limit)
                        .offset(offset)
                    )
                )
                .scalars()
                .all()
            )
        return [_asset_to_domain(row) for row in rows]


def _asset_to_model(asset: InformationAsset) -> InformationAssetModel:
    return InformationAssetModel(
        id=asset.id,
        file_name=asset.file_name,
        file_type=asset.file_type.value,
        file_hash=asset.file_hash.value,
        file_size_bytes=asset.file_size_bytes,
        status=asset.status.value,
        row_count=asset.row_count,
        ingested_at=asset.ingested_at,
        completed_at=asset.completed_at,
    )


def _asset_to_domain(row: InformationAssetModel) -> InformationAsset:
    asset = InformationAsset(
        id=row.id,
        file_name=row.file_name,
        file_type=FileType(row.file_type),
        file_hash=SHA256Hash(row.file_hash),
        file_size_bytes=row.file_size_bytes,
        row_count=row.row_count,
    )
    asset.status = AssetStatus(row.status)
    asset.ingested_at = row.ingested_at
    asset.completed_at = row.completed_at
    return asset


def _report_to_model(report: AnalysisReport) -> AnalysisReportModel:
    return AnalysisReportModel(
        id=report.id,
        asset_id=report.asset_id,
        execution_id=report.execution_id,
        sensitivity_level=report.sensitivity_level.value,
        business_categories=[c.value for c in report.business_categories],
        regulatory_flags=[f.value for f in report.regulatory_flags],
        classification_rationale=report.classification_rationale,
        detectors_used=report.detectors_used,
        detection_duration_ms=report.detection_duration_ms,
        schema_profile=asdict(report.schema_profile),
        created_at=report.created_at,
    )


def _report_to_domain(row: AnalysisReportModel, finding_rows: list[SensitiveDataFindingModel]) -> AnalysisReport:
    report = AnalysisReport(
        id=row.id,
        asset_id=row.asset_id,
        execution_id=row.execution_id,
        schema_profile=SchemaProfile(**row.schema_profile) if row.schema_profile else None,
        findings=[_finding_to_domain(f) for f in finding_rows],
        sensitivity_level=SensitivityLevel(row.sensitivity_level),
        business_categories=[BusinessCategory(c) for c in row.business_categories],
        regulatory_flags=[RegulatoryFlag(f) for f in row.regulatory_flags],
        classification_rationale=row.classification_rationale,
        detectors_used=row.detectors_used,
        detection_duration_ms=row.detection_duration_ms,
    )
    report.created_at = row.created_at
    return report


def _finding_to_model(finding: SensitiveDataFinding, report_id: uuid.UUID) -> SensitiveDataFindingModel:
    return SensitiveDataFindingModel(
        id=finding.id,
        report_id=report_id,
        asset_id=finding.asset_id,
        column_index=finding.column_index,
        column_name=finding.column_name,
        row_indices=finding.row_indices,
        data_type=finding.data_type.value,
        category=finding.category.value,
        confidence=finding.confidence.value,
        detector_id=finding.detector_id,
        sample_match=finding.sample_match,
        occurrence_count=finding.occurrence_count,
        lopd_category=finding.lopd_category.value if finding.lopd_category else None,
        detected_at=finding.detected_at,
    )


def _finding_to_domain(row: SensitiveDataFindingModel) -> SensitiveDataFinding:
    finding = SensitiveDataFinding(
        id=row.id,
        asset_id=row.asset_id,
        column_index=row.column_index,
        column_name=row.column_name,
        row_indices=list(row.row_indices),
        data_type=SensitiveDataType(row.data_type),
        category=SensitiveCategory(row.category),
        confidence=Confidence(row.confidence),
        detector_id=row.detector_id,
        sample_match=row.sample_match,
        occurrence_count=row.occurrence_count,
        lopd_category=LOPDCategory(row.lopd_category) if row.lopd_category else None,
    )
    finding.detected_at = row.detected_at
    return finding


def _risk_to_model(risk: RiskAssessment) -> RiskAssessmentModel:
    return RiskAssessmentModel(
        id=risk.id,
        asset_id=risk.asset_id,
        execution_id=risk.execution_id,
        overall_risk=risk.overall_risk.value,
        risk_factors=[asdict(f) for f in risk.risk_factors],
        regulatory_risks=[
            {
                "regulation": r.regulation,
                "article": r.article,
                "risk_description": r.risk_description,
                "severity": r.severity.value,
            }
            for r in risk.regulatory_risks
        ],
        requires_dpia=risk.requires_dpia,
        assessment_rationale=risk.assessment_rationale,
        assessed_at=risk.assessed_at,
    )


def _risk_to_domain(row: RiskAssessmentModel) -> RiskAssessment:
    risk = RiskAssessment(
        id=row.id,
        asset_id=row.asset_id,
        execution_id=row.execution_id,
        overall_risk=RiskLevel(row.overall_risk),
        risk_factors=[RiskFactor(**f) for f in row.risk_factors],
        regulatory_risks=[
            RegulatoryRisk(
                regulation=r["regulation"],
                article=r["article"],
                risk_description=r["risk_description"],
                severity=RiskLevel(r["severity"]),
            )
            for r in row.regulatory_risks
        ],
        requires_dpia=row.requires_dpia,
        assessment_rationale=row.assessment_rationale,
    )
    risk.assessed_at = row.assessed_at
    return risk


def _pipeline_to_model(pipeline: PipelineExecution) -> PipelineExecutionModel:
    return PipelineExecutionModel(
        id=pipeline.id,
        asset_id=pipeline.asset_id,
        status=pipeline.status.value,
        started_at=pipeline.started_at,
        completed_at=pipeline.completed_at,
        steps=[
            {
                "step_name": s.step_name,
                "started_at": s.started_at.isoformat(),
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                "duration_ms": s.duration_ms,
                "status": s.status.value,
            }
            for s in pipeline.steps_completed
        ],
        error=pipeline.error,
    )


def _pipeline_to_domain(row: PipelineExecutionModel) -> PipelineExecution:
    pipeline = PipelineExecution(id=row.id, asset_id=row.asset_id)
    pipeline.status = ExecutionStatus(row.status)
    pipeline.started_at = row.started_at
    pipeline.completed_at = row.completed_at
    pipeline.error = row.error
    pipeline.steps_completed = [
        PipelineStep(
            step_name=s["step_name"],
            started_at=datetime.fromisoformat(s["started_at"]),
            completed_at=datetime.fromisoformat(s["completed_at"]) if s["completed_at"] else None,
            duration_ms=s["duration_ms"],
            status=StepStatus(s["status"]),
        )
        for s in row.steps
    ]
    return pipeline
