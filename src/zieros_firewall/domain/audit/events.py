from __future__ import annotations

import uuid
from dataclasses import dataclass

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class AuditEntryCreated(DomainEvent):
    entry_id: uuid.UUID = uuid.UUID(int=0)
    event_type: str = ""
