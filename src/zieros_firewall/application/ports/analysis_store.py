from __future__ import annotations

import uuid
from abc import ABC, abstractmethod

from zieros_firewall.application.dto.results import AnalyzeAssetResult
from zieros_firewall.domain.ingestion.entities import InformationAsset


class AnalysisResultStore(ABC):
    @abstractmethod
    async def save(self, result: AnalyzeAssetResult) -> None: ...

    @abstractmethod
    async def get_result(self, asset_id: uuid.UUID) -> AnalyzeAssetResult | None: ...

    @abstractmethod
    async def list_assets(self, *, limit: int = 50, offset: int = 0) -> list[InformationAsset]: ...
