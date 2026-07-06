from __future__ import annotations

import time
import uuid
from typing import Any

from zieros_firewall.domain.analysis.classifier import Classifier
from zieros_firewall.domain.analysis.detector import Detector
from zieros_firewall.domain.analysis.entities import (
    AnalysisReport,
    SchemaProfile,
    SensitiveDataFinding,
)
from zieros_firewall.domain.analysis.value_objects import SensitiveDataType
from zieros_firewall.infrastructure.observability.logging import get_logger

logger = get_logger(__name__)


class AnalysisEngine:
    def __init__(
        self,
        detectors: list[Detector],
        classifier: Classifier,
    ) -> None:
        self._detectors = detectors
        self._classifier = classifier

    def analyze(
        self,
        *,
        asset_id: uuid.UUID,
        execution_id: uuid.UUID,
        rows: list[dict[str, Any]],
        columns: list[str],
    ) -> AnalysisReport:
        start = time.monotonic()

        schema_profile = self._build_schema_profile(rows, columns)
        findings = self._run_detectors(asset_id, rows, columns)
        findings = self._deduplicate_findings(findings)

        report = AnalysisReport(
            asset_id=asset_id,
            execution_id=execution_id,
            schema_profile=schema_profile,
            findings=findings,
            detectors_used=[d.detector_id for d in self._detectors],
            detection_duration_ms=int((time.monotonic() - start) * 1000),
        )

        self._classifier.classify(schema_profile, report)

        logger.info(
            "analysis_complete",
            asset_id=str(asset_id),
            findings=report.total_findings,
            sensitivity=report.sensitivity_level.value,
            duration_ms=report.detection_duration_ms,
        )
        return report

    def _build_schema_profile(self, rows: list[dict[str, Any]], columns: list[str]) -> SchemaProfile:
        inferred_types: dict[str, str] = {}
        null_percentages: dict[str, float] = {}
        unique_counts: dict[str, int] = {}
        total = len(rows)

        for col in columns:
            values = [row.get(col) for row in rows]
            non_null = [v for v in values if v is not None and str(v).strip()]
            null_percentages[col] = ((total - len(non_null)) / total * 100) if total else 0.0
            unique_counts[col] = len({str(v) for v in non_null})

            if non_null:
                sample = non_null[0]
                if isinstance(sample, (int, float)):
                    inferred_types[col] = "numeric"
                else:
                    inferred_types[col] = "string"
            else:
                inferred_types[col] = "unknown"

        return SchemaProfile(
            column_count=len(columns),
            row_count=total,
            inferred_types=inferred_types,
            null_percentages=null_percentages,
            unique_counts=unique_counts,
        )

    def _run_detectors(
        self,
        asset_id: uuid.UUID,
        rows: list[dict[str, Any]],
        columns: list[str],
    ) -> list[SensitiveDataFinding]:
        findings: list[SensitiveDataFinding] = []
        for row_idx, row in enumerate(rows):
            for col_idx, col_name in enumerate(columns):
                cell = row.get(col_name)
                if cell is None:
                    continue
                for detector in self._detectors:
                    findings.extend(detector.detect(cell, col_name, col_idx, row_idx))
        return findings

    def _deduplicate_findings(self, findings: list[SensitiveDataFinding]) -> list[SensitiveDataFinding]:
        grouped: dict[tuple[int, SensitiveDataType], SensitiveDataFinding] = {}
        for f in findings:
            key = (f.column_index, f.data_type)
            if key in grouped:
                existing = grouped[key]
                existing.row_indices.extend(f.row_indices)
                existing.occurrence_count = len(existing.row_indices)
                if f.confidence.value > existing.confidence.value:
                    existing.confidence = f.confidence
            else:
                grouped[key] = f
        return list(grouped.values())
