from __future__ import annotations

import csv
import io
import uuid
from io import BytesIO
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from zieros_firewall.application.services.analysis_engine import AnalysisEngine
from zieros_firewall.application.services.ingestion_service import IngestionService
from zieros_firewall.application.use_cases.analyze_asset import AnalyzeAssetUseCase
from zieros_firewall.domain.ingestion.value_objects import FileType
from zieros_firewall.infrastructure.classifiers.rule_based_classifier import RuleBasedClassifier
from zieros_firewall.infrastructure.detectors.regex_detector import RegexDetector
from zieros_firewall.infrastructure.events.in_process_event_bus import InProcessEventBus
from zieros_firewall.infrastructure.file_readers.csv_reader import CsvReader
from zieros_firewall.infrastructure.persistence.sqlalchemy.analysis_store import (
    SqlAlchemyAnalysisStore,
)
from zieros_firewall.infrastructure.persistence.sqlalchemy.models import Base
from zieros_firewall.infrastructure.risk.deterministic_risk_engine import DeterministicRiskEngine


async def _make_store(tmp_path: Path) -> SqlAlchemyAnalysisStore:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/test.db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    return SqlAlchemyAnalysisStore(factory)


def _analyze_sample() -> object:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["nombre", "email", "dni"])
    writer.writerow(["Ana", "ana@empresa.com", "12345678Z"])
    use_case = AnalyzeAssetUseCase(
        ingestion_service=IngestionService([CsvReader()]),
        analysis_engine=AnalysisEngine(detectors=[RegexDetector()], classifier=RuleBasedClassifier()),
        risk_engine=DeterministicRiskEngine(),
        event_bus=InProcessEventBus(),
    )
    return use_case.execute(
        file_name="clientes.csv",
        file_type=FileType.CSV,
        file_content=BytesIO(buf.getvalue().encode("utf-8")),
    )


class TestSqlAlchemyAnalysisStore:
    async def test_save_and_get_round_trip(self, tmp_path: Path) -> None:
        store = await _make_store(tmp_path)
        result = _analyze_sample()
        await store.save(result)  # type: ignore[arg-type]

        loaded = await store.get_result(result.asset.id)  # type: ignore[attr-defined]
        assert loaded is not None
        assert loaded.asset.id == result.asset.id  # type: ignore[attr-defined]
        assert loaded.asset.file_name == "clientes.csv"
        assert loaded.asset.file_hash.value == result.asset.file_hash.value  # type: ignore[attr-defined]
        assert loaded.report.sensitivity_level == result.report.sensitivity_level  # type: ignore[attr-defined]
        assert loaded.report.total_findings == result.report.total_findings  # type: ignore[attr-defined]
        assert loaded.risk_assessment.overall_risk == result.risk_assessment.overall_risk  # type: ignore[attr-defined]
        assert loaded.risk_assessment.requires_dpia == result.risk_assessment.requires_dpia  # type: ignore[attr-defined]
        assert loaded.pipeline.status == result.pipeline.status  # type: ignore[attr-defined]
        assert len(loaded.pipeline.steps_completed) == len(result.pipeline.steps_completed)  # type: ignore[attr-defined]

        loaded_types = {f.data_type for f in loaded.report.findings}
        original_types = {f.data_type for f in result.report.findings}  # type: ignore[attr-defined]
        assert loaded_types == original_types

    async def test_get_missing_returns_none(self, tmp_path: Path) -> None:
        store = await _make_store(tmp_path)
        assert await store.get_result(uuid.uuid4()) is None

    async def test_list_assets(self, tmp_path: Path) -> None:
        store = await _make_store(tmp_path)
        result = _analyze_sample()
        await store.save(result)  # type: ignore[arg-type]

        assets = await store.list_assets()
        assert len(assets) == 1
        assert assets[0].file_name == "clientes.csv"

    async def test_list_assets_pagination(self, tmp_path: Path) -> None:
        store = await _make_store(tmp_path)
        for _ in range(3):
            await store.save(_analyze_sample())  # type: ignore[arg-type]

        assert len(await store.list_assets(limit=2)) == 2
        assert len(await store.list_assets(limit=50, offset=2)) == 1
