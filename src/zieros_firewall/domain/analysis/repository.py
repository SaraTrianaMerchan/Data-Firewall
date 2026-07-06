from __future__ import annotations

import uuid
from abc import abstractmethod

from zieros_firewall.domain.analysis.entities import AnalysisReport
from zieros_firewall.domain.shared.repository import Repository


class AnalysisReportRepository(Repository[AnalysisReport]):  # type: ignore[type-var]
    @abstractmethod
    async def get_by_asset_id(self, asset_id: uuid.UUID) -> AnalysisReport | None: ...
