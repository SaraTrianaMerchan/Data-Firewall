from __future__ import annotations

from collections import defaultdict

from zieros_firewall.application.ports.event_bus import EventBus, EventHandler
from zieros_firewall.domain.shared.domain_event import DomainEvent
from zieros_firewall.infrastructure.observability.logging import get_logger

logger = get_logger(__name__)


class InProcessEventBus(EventBus):
    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)

    def publish(self, event: DomainEvent) -> None:
        event_type = event.event_type
        handlers = self._handlers.get(event_type, [])
        logger.debug("publishing_event", event_type=event_type, handlers_count=len(handlers))
        for handler in handlers:
            try:
                handler(event)
            except Exception:
                logger.exception("event_handler_failed", event_type=event_type)
                raise

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        handlers = self._handlers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)
