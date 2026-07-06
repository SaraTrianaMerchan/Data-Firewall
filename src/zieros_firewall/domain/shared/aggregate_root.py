from __future__ import annotations

import uuid

from zieros_firewall.domain.shared.domain_event import DomainEvent
from zieros_firewall.domain.shared.entity import Entity


class AggregateRoot(Entity):
    def __init__(self, id: uuid.UUID | None = None) -> None:
        super().__init__(id)
        self._domain_events: list[DomainEvent] = []

    def register_event(self, event: DomainEvent) -> None:
        self._domain_events.append(event)

    def collect_events(self) -> list[DomainEvent]:
        events = list(self._domain_events)
        self._domain_events.clear()
        return events
