from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ActionType(str, Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    ANONYMIZE = "ANONYMIZE"
    MASK = "MASK"
    HASH = "HASH"
    REDACT = "REDACT"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


class ConditionOperator(str, Enum):
    EQUALS = "EQUALS"
    NOT_EQUALS = "NOT_EQUALS"
    CONTAINS = "CONTAINS"
    GREATER_THAN = "GREATER_THAN"
    LESS_THAN = "LESS_THAN"
    IN = "IN"
    NOT_IN = "NOT_IN"


@dataclass(frozen=True)
class PolicyCondition:
    field: str
    operator: ConditionOperator
    value: Any


@dataclass(frozen=True)
class PolicyAction:
    type: ActionType
    parameters: dict[str, Any] = field(default_factory=dict)
