from __future__ import annotations

import uuid
from abc import abstractmethod

from zieros_firewall.domain.decision.entities import FirewallVerdict
from zieros_firewall.domain.shared.repository import Repository


class VerdictRepository(Repository[FirewallVerdict]):  # type: ignore[type-var]
    @abstractmethod
    async def get_by_asset_id(self, asset_id: uuid.UUID) -> FirewallVerdict | None: ...
