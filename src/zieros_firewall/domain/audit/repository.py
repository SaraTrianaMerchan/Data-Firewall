from __future__ import annotations

import uuid
from abc import abstractmethod
from datetime import datetime

from zieros_firewall.domain.audit.entities import AuditEntry
from zieros_firewall.domain.shared.repository import Repository


class AuditRepository(Repository[AuditEntry]):
    @abstractmethod
    async def get_by_asset_id(self, asset_id: uuid.UUID) -> list[AuditEntry]: ...

    @abstractmethod
    async def get_by_execution_id(self, execution_id: uuid.UUID) -> list[AuditEntry]: ...

    @abstractmethod
    async def query(
        self,
        *,
        asset_id: uuid.UUID | None = None,
        event_type: str | None = None,
        component: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEntry]: ...
