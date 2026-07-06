from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from zieros_firewall.domain.audit.value_objects import AuditOutcome
from zieros_firewall.domain.shared.aggregate_root import AggregateRoot


class AuditEntry(AggregateRoot):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID | None = None,
        execution_id: uuid.UUID | None = None,
        event_type: str,
        actor: str = "system",
        action: str,
        component: str,
        details: dict[str, Any] | None = None,
        duration_ms: int | None = None,
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.execution_id = execution_id
        self.event_type = event_type
        self.actor = actor
        self.action = action
        self.component = component
        self.details = details or {}
        self.duration_ms = duration_ms
        self.outcome = outcome
        self.created_at = datetime.now(UTC)
