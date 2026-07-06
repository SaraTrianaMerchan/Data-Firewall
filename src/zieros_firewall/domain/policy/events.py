from __future__ import annotations

import uuid
from dataclasses import dataclass

from zieros_firewall.domain.shared.domain_event import DomainEvent


@dataclass(frozen=True)
class PolicyCreated(DomainEvent):
    policy_id: uuid.UUID = uuid.UUID(int=0)
    name: str = ""
    rules_count: int = 0


@dataclass(frozen=True)
class PolicyUpdated(DomainEvent):
    policy_id: uuid.UUID = uuid.UUID(int=0)
    version: int = 0
