from __future__ import annotations

import uuid
from dataclasses import dataclass

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class PassportGenerated(DomainEvent):
    asset_id: uuid.UUID = uuid.UUID(int=0)
    passport_id: uuid.UUID = uuid.UUID(int=0)
    version: int = 1
