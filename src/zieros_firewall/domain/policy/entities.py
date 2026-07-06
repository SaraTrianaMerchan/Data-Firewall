from __future__ import annotations

import uuid
from datetime import UTC, datetime

from zieros_firewall.domain.policy.value_objects import PolicyAction, PolicyCondition
from zieros_firewall.domain.shared.aggregate_root import AggregateRoot
from zieros_firewall.domain.shared.entity import Entity


class PolicyRule(Entity):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        condition: PolicyCondition,
        action: PolicyAction,
        regulatory_reference: str | None = None,
        enabled: bool = True,
    ) -> None:
        super().__init__(id)
        self.condition = condition
        self.action = action
        self.regulatory_reference = regulatory_reference
        self.enabled = enabled


class Policy(AggregateRoot):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        name: str,
        description: str = "",
        priority: int = 0,
        enabled: bool = True,
        rules: list[PolicyRule] | None = None,
        regulatory_reference: str | None = None,
    ) -> None:
        super().__init__(id)
        self.name = name
        self.description = description
        self.priority = priority
        self.enabled = enabled
        self.rules = rules or []
        self.regulatory_reference = regulatory_reference
        self.version = 1
        self.created_at = datetime.now(UTC)
        self.updated_at = datetime.now(UTC)

    def add_rule(self, rule: PolicyRule) -> None:
        self.rules.append(rule)
        self._bump_version()

    def enable(self) -> None:
        self.enabled = True
        self._bump_version()

    def disable(self) -> None:
        self.enabled = False
        self._bump_version()

    def _bump_version(self) -> None:
        self.version += 1
        self.updated_at = datetime.now(UTC)
