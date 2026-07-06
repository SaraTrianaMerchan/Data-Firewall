from __future__ import annotations

import uuid
from abc import abstractmethod

from zieros_firewall.domain.shared.repository import Repository
from zieros_firewall.domain.trust.entities import TrustScore


class TrustScoreRepository(Repository[TrustScore]):  # type: ignore[type-var]
    @abstractmethod
    async def get_by_asset_id(self, asset_id: uuid.UUID) -> TrustScore | None: ...
