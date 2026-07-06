from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class VerdictIssued(DomainEvent):
    asset_id: uuid.UUID = uuid.UUID(int=0)
    decision: str = ""
    actions_count: int = 0


@dataclass(frozen=True)
class AssetBlocked(DomainEvent):
    asset_id: uuid.UUID = uuid.UUID(int=0)
    reasons: list[str] = field(default_factory=list)
    regulatory_basis: list[str] = field(default_factory=list)
