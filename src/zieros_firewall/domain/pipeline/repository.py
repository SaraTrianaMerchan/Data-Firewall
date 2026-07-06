from __future__ import annotations

import uuid
from abc import abstractmethod

from zieros_firewall.domain.pipeline.entities import PipelineExecution
from zieros_firewall.domain.shared.repository import Repository


class PipelineExecutionRepository(Repository[PipelineExecution]):
    @abstractmethod
    async def get_by_asset_id(self, asset_id: uuid.UUID) -> list[PipelineExecution]: ...
