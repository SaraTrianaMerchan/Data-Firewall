from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from zieros_firewall.domain.analysis.value_objects import RegulatoryFlag, SensitivityLevel
from zieros_firewall.domain.passport.value_objects import (
    AssetProvenance,
    AuthorizedModel,
    CustodyEntry,
    PassportSignature,
    PolicySummary,
    ProtectionSummary,
    ScoreSnapshot,
)
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel
from zieros_firewall.domain.shared.aggregate_root import AggregateRoot


@dataclass
class PassportHistoryEntry:
    action: str
    details: dict[str, Any]
    performed_by: str = "system"
    performed_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.performed_at is None:
            self.performed_at = datetime.now(UTC)


class DataPassport(AggregateRoot):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
        execution_id: uuid.UUID,
        asset_hash: str,
        asset_type: str,
        sensitivity_level: SensitivityLevel,
        risk_level: RiskLevel,
        trust_score_value: float,
        policies_applied: list[PolicySummary] | None = None,
        protections_applied: list[ProtectionSummary] | None = None,
        authorized_models: list[AuthorizedModel] | None = None,
        regulatory_compliance: list[RegulatoryFlag] | None = None,
        provenance: AssetProvenance | None = None,
        custody_chain: list[CustodyEntry] | None = None,
        score_history: list[ScoreSnapshot] | None = None,
        signature: PassportSignature | None = None,
        expiry_days: int = 30,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.execution_id = execution_id
        self.asset_hash = asset_hash
        self.asset_type = asset_type
        self.sensitivity_level = sensitivity_level
        self.risk_level = risk_level
        self.trust_score_value = trust_score_value
        self.policies_applied = policies_applied or []
        self.protections_applied = protections_applied or []
        self.authorized_models = authorized_models or []
        self.regulatory_compliance = regulatory_compliance or []
        self.provenance = provenance
        self.custody_chain = custody_chain or []
        self.score_history = score_history or []
        self.signature = signature
        self.version = 1
        self.created_at = datetime.now(UTC)
        self.expires_at = datetime.now(UTC) + timedelta(days=expiry_days)
        self.history: list[PassportHistoryEntry] = []

    @property
    def is_expired(self) -> bool:
        return datetime.now(UTC) > self.expires_at

    def add_custody_entry(self, entry: CustodyEntry) -> None:
        self.custody_chain.append(entry)

    def add_history_entry(self, entry: PassportHistoryEntry) -> None:
        self.history.append(entry)
