from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from zieros_firewall.application.ports.event_bus import EventBus
from zieros_firewall.application.services.analysis_engine import AnalysisEngine
from zieros_firewall.application.services.ingestion_service import IngestionService
from zieros_firewall.domain.analysis.entities import AnalysisReport
from zieros_firewall.domain.ingestion.entities import InformationAsset
from zieros_firewall.domain.ingestion.value_objects import FileType
from zieros_firewall.domain.pipeline.entities import PipelineExecution
from zieros_firewall.domain.pipeline.value_objects import ExecutionStatus
from zieros_firewall.domain.risk_assessment.entities import RiskAssessment
from zieros_firewall.infrastructure.observability.logging import get_logger
from zieros_firewall.infrastructure.risk.deterministic_risk_engine import DeterministicRiskEngine

logger = get_logger(__name__)


@dataclass
class AnalyzeAssetResult:
    asset: InformationAsset
    report: AnalysisReport
    risk_assessment: RiskAssessment
    pipeline: PipelineExecution


class AnalyzeAssetUseCase:
    def __init__(
        self,
        *,
        ingestion_service: IngestionService,
        analysis_engine: AnalysisEngine,
        risk_engine: DeterministicRiskEngine,
        event_bus: EventBus,
    ) -> None:
        self._ingestion = ingestion_service
        self._analysis = analysis_engine
        self._risk_engine = risk_engine
        self._event_bus = event_bus

    def execute(
        self,
        *,
        file_name: str,
        file_type: FileType,
        file_content: BytesIO,
    ) -> AnalyzeAssetResult:
        asset, rows, columns = self._ingestion.ingest(
            file_name=file_name, file_type=file_type, file_content=file_content
        )
        pipeline = PipelineExecution(asset_id=asset.id)

        for event in asset.collect_events():
            self._event_bus.publish(event)

        try:
            pipeline.advance_to(ExecutionStatus.ANALYZING)
            step = pipeline.start_step("analysis")
            report = self._analysis.analyze(
                asset_id=asset.id,
                execution_id=pipeline.id,
                rows=rows,
                columns=columns,
            )
            pipeline.complete_step(step)

            pipeline.advance_to(ExecutionStatus.ASSESSING_RISK)
            step = pipeline.start_step("risk_assessment")
            risk_assessment = self._risk_engine.assess(report, pipeline.id)
            pipeline.complete_step(step)

            asset.mark_completed()
            pipeline.mark_completed()

            logger.info(
                "pipeline_completed",
                asset_id=str(asset.id),
                execution_id=str(pipeline.id),
                sensitivity=report.sensitivity_level.value,
                risk=risk_assessment.overall_risk.value,
                findings=report.total_findings,
                duration_ms=pipeline.duration_ms,
            )

        except Exception as e:
            asset.mark_failed()
            pipeline.mark_failed(str(e))
            logger.error(
                "pipeline_failed",
                asset_id=str(asset.id),
                execution_id=str(pipeline.id),
                error=str(e),
            )
            raise

        return AnalyzeAssetResult(
            asset=asset,
            report=report,
            risk_assessment=risk_assessment,
            pipeline=pipeline,
        )
