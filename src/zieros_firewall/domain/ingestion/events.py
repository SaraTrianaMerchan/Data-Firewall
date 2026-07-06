from __future__ import annotations

import uuid
from dataclasses import dataclass

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class AssetIngested(DomainEvent):
    asset_id: uuid.UUID = uuid.UUID(int=0)
    file_type: str = ""
    file_hash: str = ""
    row_count: int = 0
