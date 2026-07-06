from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class AssetProvenance:
    source_system: str
    source_reference: str
    ingested_by: str
    ingested_at: datetime


@dataclass(frozen=True)
class CustodyEntry:
    actor: str
    action: str
    timestamp: datetime
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ScoreSnapshot:
    score: float
    dimensions: dict[str, float]
    recorded_at: datetime


@dataclass(frozen=True)
class PassportSignature:
    algorithm: str
    value: str


@dataclass(frozen=True)
class PolicySummary:
    policy_id: str
    name: str
    triggered: bool


@dataclass(frozen=True)
class ProtectionSummary:
    column_name: str
    protection_type: str
    rows_affected: int


@dataclass(frozen=True)
class AuthorizedModel:
    model_type: str
    provider: str
    restrictions: list[str] = field(default_factory=list)
