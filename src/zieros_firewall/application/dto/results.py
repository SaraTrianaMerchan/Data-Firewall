from __future__ import annotations

from dataclasses import dataclass

from zieros_firewall.domain.analysis.entities import AnalysisReport
from zieros_firewall.domain.ingestion.entities import InformationAsset
from zieros_firewall.domain.pipeline.entities import PipelineExecution
from zieros_firewall.domain.risk_assessment.entities import RiskAssessment


@dataclass
class AnalyzeAssetResult:
    asset: InformationAsset
    report: AnalysisReport
    risk_assessment: RiskAssessment
    pipeline: PipelineExecution
