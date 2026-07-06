from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from zieros_firewall.domain.shared.domain_event import DomainEvent

EventHandler = Callable[[DomainEvent], None]


class EventBus(ABC):
    @abstractmethod
    def publish(self, event: DomainEvent) -> None: ...

    @abstractmethod
    def subscribe(self, event_type: str, handler: EventHandler) -> None: ...

    @abstractmethod
    def unsubscribe(self, event_type: str, handler: EventHandler) -> None: ...
