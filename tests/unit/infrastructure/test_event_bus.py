from __future__ import annotations

import pytest

from zieros_firewall.domain.shared.domain_event import DomainEvent
from zieros_firewall.infrastructure.events.in_process_event_bus import InProcessEventBus


class TestInProcessEventBus:
    def test_publish_calls_handler(self) -> None:
        bus = InProcessEventBus()
        received = []
        bus.subscribe("DomainEvent", lambda e: received.append(e))
        event = DomainEvent()
        bus.publish(event)
        assert len(received) == 1
        assert received[0] is event

    def test_multiple_handlers(self) -> None:
        bus = InProcessEventBus()
        calls = {"a": 0, "b": 0}
        bus.subscribe("DomainEvent", lambda e: calls.update(a=calls["a"] + 1))
        bus.subscribe("DomainEvent", lambda e: calls.update(b=calls["b"] + 1))
        bus.publish(DomainEvent())
        assert calls["a"] == 1
        assert calls["b"] == 1

    def test_no_handlers_does_not_fail(self) -> None:
        bus = InProcessEventBus()
        bus.publish(DomainEvent())

    def test_unsubscribe(self) -> None:
        bus = InProcessEventBus()
        received = []
        handler = lambda e: received.append(e)  # noqa: E731
        bus.subscribe("DomainEvent", handler)
        bus.unsubscribe("DomainEvent", handler)
        bus.publish(DomainEvent())
        assert received == []

    def test_handler_exception_propagates(self) -> None:
        bus = InProcessEventBus()

        def bad_handler(e: DomainEvent) -> None:
            raise RuntimeError("boom")

        bus.subscribe("DomainEvent", bad_handler)
        with pytest.raises(RuntimeError, match="boom"):
            bus.publish(DomainEvent())
