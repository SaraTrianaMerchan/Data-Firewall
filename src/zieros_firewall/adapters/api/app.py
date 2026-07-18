from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from zieros_firewall.adapters.api.routers.assets import router as assets_router
from zieros_firewall.application.ports.analysis_store import AnalysisResultStore
from zieros_firewall.application.use_cases.analyze_asset import AnalyzeAssetUseCase
from zieros_firewall.domain.ingestion.exceptions import InvalidFileError, UnsupportedFileTypeError
from zieros_firewall.infrastructure.config.settings import settings
from zieros_firewall.infrastructure.observability.logging import setup_logging


def build_use_case() -> AnalyzeAssetUseCase:
    from zieros_firewall.application.services.analysis_engine import AnalysisEngine
    from zieros_firewall.application.services.ingestion_service import IngestionService
    from zieros_firewall.infrastructure.classifiers.rule_based_classifier import RuleBasedClassifier
    from zieros_firewall.infrastructure.detectors.regex_detector import RegexDetector
    from zieros_firewall.infrastructure.events.in_process_event_bus import InProcessEventBus
    from zieros_firewall.infrastructure.file_readers.csv_reader import CsvReader
    from zieros_firewall.infrastructure.file_readers.excel_reader import ExcelReader
    from zieros_firewall.infrastructure.risk.deterministic_risk_engine import DeterministicRiskEngine

    return AnalyzeAssetUseCase(
        ingestion_service=IngestionService([CsvReader(), ExcelReader()]),
        analysis_engine=AnalysisEngine(
            detectors=[RegexDetector()],
            classifier=RuleBasedClassifier(),
        ),
        risk_engine=DeterministicRiskEngine(),
        event_bus=InProcessEventBus(),
    )


def build_store() -> AnalysisResultStore:
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from zieros_firewall.infrastructure.persistence.sqlalchemy.analysis_store import (
        SqlAlchemyAnalysisStore,
    )

    engine = create_async_engine(settings.database_url, echo=settings.database_echo)
    return SqlAlchemyAnalysisStore(async_sessionmaker(engine, expire_on_commit=False))


def create_app(store: AnalysisResultStore | None = None) -> FastAPI:
    setup_logging(settings.log_level, settings.log_format)

    app = FastAPI(
        title="ZierOS Data Firewall",
        description="La capa de confianza entre los datos de una organización y la IA",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.store = store if store is not None else build_store()
    app.state.use_case = build_use_case()

    app.include_router(assets_router)

    @app.exception_handler(InvalidFileError)
    async def invalid_file_handler(request: Request, exc: InvalidFileError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)})

    @app.exception_handler(UnsupportedFileTypeError)
    async def unsupported_type_handler(request: Request, exc: UnsupportedFileTypeError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, content={"detail": str(exc)})

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": settings.otel_service_name}

    return app
