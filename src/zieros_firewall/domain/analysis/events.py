from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class AssetAnalyzed(DomainEvent):
    asset_id: uuid.UUID = uuid.UUID(int=0)
    findings_count: int = 0
    sensitivity_level: str = ""
    categories: list[str] = field(default_factory=list)
