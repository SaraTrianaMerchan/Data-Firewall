from __future__ import annotations

import uuid
from abc import abstractmethod

from zieros_firewall.domain.passport.entities import DataPassport
from zieros_firewall.domain.shared.repository import Repository


class PassportRepository(Repository[DataPassport]):
    @abstractmethod
    async def get_by_asset_id(self, asset_id: uuid.UUID) -> DataPassport | None: ...
