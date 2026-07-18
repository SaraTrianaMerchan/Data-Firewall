from __future__ import annotations

import secrets

from fastapi import HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader

from zieros_firewall.application.ports.analysis_store import AnalysisResultStore
from zieros_firewall.application.use_cases.analyze_asset import AnalyzeAssetUseCase
from zieros_firewall.infrastructure.config.settings import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(api_key: str | None = Security(api_key_header)) -> None:
    if api_key is None or not secrets.compare_digest(api_key, settings.api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )


def get_store(request: Request) -> AnalysisResultStore:
    store: AnalysisResultStore = request.app.state.store
    return store


def get_use_case(request: Request) -> AnalyzeAssetUseCase:
    use_case: AnalyzeAssetUseCase = request.app.state.use_case
    return use_case
