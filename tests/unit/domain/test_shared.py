from __future__ import annotations

import uuid

import pytest

from zieros_firewall.domain.shared.aggregate_root import AggregateRoot
from zieros_firewall.domain.shared.domain_event import DomainEvent
from zieros_firewall.domain.shared.entity import Entity
from zieros_firewall.domain.shared.exceptions import (
    DomainError,
    EntityNotFoundError,
    PolicyViolationError,
    ValidationError,
)
from zieros_firewall.domain.shared.value_object import ValueObject


class TestEntity:
    def test_auto_generates_uuid(self) -> None:
        entity = Entity()
        assert isinstance(entity.id, uuid.UUID)

    def test_uses_provided_id(self) -> None:
        fixed_id = uuid.uuid4()
        entity = Entity(id=fixed_id)
        assert entity.id == fixed_id

    def test_equality_by_id(self) -> None:
        fixed_id = uuid.uuid4()
        e1 = Entity(id=fixed_id)
        e2 = Entity(id=fixed_id)
        assert e1 == e2

    def test_inequality_different_ids(self) -> None:
        assert Entity() != Entity()

    def test_equality_not_implemented_for_other_types(self) -> None:
        assert Entity().__eq__("not an entity") is NotImplemented

    def test_hash_by_id(self) -> None:
        fixed_id = uuid.uuid4()
        e1 = Entity(id=fixed_id)
        e2 = Entity(id=fixed_id)
        assert hash(e1) == hash(e2)

    def test_repr(self) -> None:
        entity = Entity()
        assert "Entity(id=" in repr(entity)


class TestAggregateRoot:
    def test_register_and_collect_events(self) -> None:
        agg = AggregateRoot()
        event = DomainEvent()
        agg.register_event(event)
        collected = agg.collect_events()
        assert len(collected) == 1
        assert collected[0] is event

    def test_collect_clears_events(self) -> None:
        agg = AggregateRoot()
        agg.register_event(DomainEvent())
        agg.collect_events()
        assert agg.collect_events() == []


class TestDomainEvent:
    def test_auto_fields(self) -> None:
        event = DomainEvent()
        assert isinstance(event.event_id, uuid.UUID)
        assert event.occurred_at is not None
        assert event.correlation_id is None
        assert event.metadata == {}

    def test_event_type_returns_class_name(self) -> None:
        assert DomainEvent().event_type == "DomainEvent"

    def test_frozen(self) -> None:
        event = DomainEvent()
        with pytest.raises(AttributeError):
            event.correlation_id = uuid.uuid4()  # type: ignore[misc]


class TestValueObject:
    def test_equality_by_attrs(self) -> None:
        class Price(ValueObject):
            def __init__(self, amount: float) -> None:
                self.amount = amount

        assert Price(10.0) == Price(10.0)
        assert Price(10.0) != Price(20.0)

    def test_not_equal_to_different_class(self) -> None:
        class A(ValueObject):
            def __init__(self) -> None:
                self.x = 1

        class B(ValueObject):
            def __init__(self) -> None:
                self.x = 1

        assert A().__eq__(B()) is NotImplemented


class TestExceptions:
    def test_entity_not_found(self) -> None:
        err = EntityNotFoundError("Policy", "abc-123")
        assert err.entity_type == "Policy"
        assert err.entity_id == "abc-123"
        assert "Policy" in str(err)

    def test_hierarchy(self) -> None:
        assert issubclass(EntityNotFoundError, DomainError)
        assert issubclass(ValidationError, DomainError)
        assert issubclass(PolicyViolationError, DomainError)
