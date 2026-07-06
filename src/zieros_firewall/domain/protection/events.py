from __future__ import annotations

import uuid
from dataclasses import dataclass

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class AssetProtected(DomainEvent):
    asset_id: uuid.UUID = uuid.UUID(int=0)
    protections_count: int = 0
