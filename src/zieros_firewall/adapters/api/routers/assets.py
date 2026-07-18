from __future__ import annotations

import uuid
from io import BytesIO
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from zieros_firewall.adapters.api.dependencies import get_store, get_use_case, require_api_key
from zieros_firewall.adapters.api.schemas.analysis import (
    AnalyzeResponse,
    AssetSummaryOut,
)
from zieros_firewall.application.ports.analysis_store import AnalysisResultStore
from zieros_firewall.application.use_cases.analyze_asset import AnalyzeAssetUseCase
from zieros_firewall.domain.ingestion.value_objects import FileType
from zieros_firewall.infrastructure.config.settings import settings

router = APIRouter(prefix="/api/v1/assets", tags=["assets"], dependencies=[Depends(require_api_key)])

StoreDep = Annotated[AnalysisResultStore, Depends(get_store)]
UseCaseDep = Annotated[AnalyzeAssetUseCase, Depends(get_use_case)]

EXTENSION_MAP: dict[str, FileType] = {
    ".csv": FileType.CSV,
    ".xlsx": FileType.XLSX,
}


@router.post("/analyze", response_model=AnalyzeResponse, status_code=status.HTTP_201_CREATED)
async def analyze_asset(
    file: UploadFile,
    use_case: UseCaseDep,
    store: StoreDep,
) -> AnalyzeResponse:
    file_name = file.filename or "unnamed"
    suffix = Path(file_name).suffix.lower()
    file_type = EXTENSION_MAP.get(suffix)
    if file_type is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{suffix}'. Supported: {', '.join(EXTENSION_MAP)}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")
    if len(content) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.max_file_size_bytes} bytes",
        )

    result = use_case.execute(
        file_name=file_name,
        file_type=file_type,
        file_content=BytesIO(content),
    )
    await store.save(result)
    return AnalyzeResponse.from_result(result)


@router.get("", response_model=list[AssetSummaryOut])
async def list_assets(
    store: StoreDep,
    limit: int = 50,
    offset: int = 0,
) -> list[AssetSummaryOut]:
    limit = max(1, min(limit, 200))
    offset = max(0, offset)
    assets = await store.list_assets(limit=limit, offset=offset)
    return [AssetSummaryOut.from_asset(a) for a in assets]


@router.get("/{asset_id}", response_model=AnalyzeResponse)
async def get_asset_report(
    asset_id: uuid.UUID,
    store: StoreDep,
) -> AnalyzeResponse:
    result = await store.get_result(asset_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return AnalyzeResponse.from_result(result)
