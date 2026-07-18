from __future__ import annotations

import csv
import io
from io import BytesIO

from zieros_firewall.application.services.analysis_engine import AnalysisEngine
from zieros_firewall.application.services.ingestion_service import IngestionService
from zieros_firewall.application.use_cases.analyze_asset import AnalyzeAssetUseCase
from zieros_firewall.domain.analysis.value_objects import (
    RegulatoryFlag,
    SensitiveCategory,
    SensitiveDataType,
    SensitivityLevel,
)
from zieros_firewall.domain.ingestion.value_objects import AssetStatus, FileType
from zieros_firewall.domain.pipeline.value_objects import ExecutionStatus
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel
from zieros_firewall.infrastructure.classifiers.rule_based_classifier import RuleBasedClassifier
from zieros_firewall.infrastructure.detectors.regex_detector import RegexDetector
from zieros_firewall.infrastructure.events.in_process_event_bus import InProcessEventBus
from zieros_firewall.infrastructure.file_readers.csv_reader import CsvReader
from zieros_firewall.infrastructure.risk.deterministic_risk_engine import DeterministicRiskEngine


def _make_csv(rows: list[list[str]]) -> BytesIO:
    buf = io.StringIO()
    writer = csv.writer(buf)
    for row in rows:
        writer.writerow(row)
    return BytesIO(buf.getvalue().encode("utf-8"))


def _build_use_case() -> AnalyzeAssetUseCase:
    return AnalyzeAssetUseCase(
        ingestion_service=IngestionService([CsvReader()]),
        analysis_engine=AnalysisEngine(
            detectors=[],
            classifier=RuleBasedClassifier(),
        ),
        risk_engine=DeterministicRiskEngine(),
        event_bus=InProcessEventBus(),
    )


def _build_use_case_with_detector() -> AnalyzeAssetUseCase:
    return AnalyzeAssetUseCase(
        ingestion_service=IngestionService([CsvReader()]),
        analysis_engine=AnalysisEngine(
            detectors=[RegexDetector()],
            classifier=RuleBasedClassifier(),
        ),
        risk_engine=DeterministicRiskEngine(),
        event_bus=InProcessEventBus(),
    )


class TestAnalyzeAssetUseCase:
    def test_clean_csv_no_findings(self) -> None:
        content = _make_csv(
            [
                ["producto", "precio", "stock"],
                ["Widget A", "19.99", "100"],
                ["Widget B", "29.99", "50"],
            ]
        )
        result = _build_use_case().execute(
            file_name="products.csv",
            file_type=FileType.CSV,
            file_content=content,
        )
        assert result.report.total_findings == 0
        assert result.report.sensitivity_level == SensitivityLevel.PUBLIC
        assert result.risk_assessment.overall_risk == RiskLevel.LOW
        assert result.asset.status == AssetStatus.COMPLETED
        assert result.pipeline.status == ExecutionStatus.COMPLETED
        assert result.pipeline.duration_ms is not None

    def test_csv_with_pii(self) -> None:
        content = _make_csv(
            [
                ["nombre", "email_cliente", "dni"],
                ["Ana García", "ana@empresa.com", "12345678Z"],
                ["Luis Pérez", "luis@empresa.com", "00000000T"],
            ]
        )
        result = _build_use_case_with_detector().execute(
            file_name="clientes.csv",
            file_type=FileType.CSV,
            file_content=content,
        )
        assert result.report.total_findings >= 2
        data_types = {f.data_type for f in result.report.findings}
        assert SensitiveDataType.PII_EMAIL in data_types
        assert SensitiveDataType.PII_DNI in data_types
        assert result.report.sensitivity_level in (
            SensitivityLevel.CONFIDENTIAL,
            SensitivityLevel.RESTRICTED,
        )
        assert RegulatoryFlag.RGPD in result.report.regulatory_flags
        for finding in result.report.findings:
            assert finding.asset_id == result.asset.id

    def test_sample_match_is_masked(self) -> None:
        content = _make_csv(
            [
                ["dni"],
                ["12345678Z"],
            ]
        )
        result = _build_use_case_with_detector().execute(
            file_name="dni.csv",
            file_type=FileType.CSV,
            file_content=content,
        )
        finding = result.report.findings[0]
        assert finding.sample_match is not None
        assert "12345678Z" not in finding.sample_match
        assert "*" in finding.sample_match

    def test_csv_with_financial_data(self) -> None:
        content = _make_csv(
            [
                ["nombre", "iban", "tarjeta"],
                ["Ana", "ES9121000418450200051332", "4111111111111111"],
            ]
        )
        result = _build_use_case_with_detector().execute(
            file_name="financial.csv",
            file_type=FileType.CSV,
            file_content=content,
        )
        categories = {f.category for f in result.report.findings}
        assert SensitiveCategory.FINANCIAL in categories

    def test_csv_with_credentials(self) -> None:
        content = _make_csv(
            [
                ["config_key", "config_value"],
                ["db_password", "password: s3cr3tP@ss!"],
            ]
        )
        result = _build_use_case_with_detector().execute(
            file_name="config.csv",
            file_type=FileType.CSV,
            file_content=content,
        )
        categories = {f.category for f in result.report.findings}
        assert SensitiveCategory.CREDENTIALS in categories
        assert result.report.sensitivity_level == SensitivityLevel.TOP_SECRET
        assert result.risk_assessment.overall_risk == RiskLevel.CRITICAL

    def test_pipeline_steps_tracked(self) -> None:
        content = _make_csv(
            [
                ["nombre", "email"],
                ["Ana", "ana@test.com"],
            ]
        )
        result = _build_use_case_with_detector().execute(
            file_name="test.csv",
            file_type=FileType.CSV,
            file_content=content,
        )
        step_names = [s.step_name for s in result.pipeline.steps_completed]
        assert "analysis" in step_names
        assert "risk_assessment" in step_names

    def test_event_bus_receives_ingestion_event(self) -> None:
        bus = InProcessEventBus()
        received = []
        bus.subscribe("AssetIngested", lambda e: received.append(e))

        use_case = AnalyzeAssetUseCase(
            ingestion_service=IngestionService([CsvReader()]),
            analysis_engine=AnalysisEngine(detectors=[], classifier=RuleBasedClassifier()),
            risk_engine=DeterministicRiskEngine(),
            event_bus=bus,
        )
        content = _make_csv([["col"], ["val"]])
        use_case.execute(file_name="t.csv", file_type=FileType.CSV, file_content=content)
        assert len(received) == 1
