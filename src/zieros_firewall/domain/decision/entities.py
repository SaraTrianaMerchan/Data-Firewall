from __future__ import annotations

import uuid
from datetime import UTC, datetime

from zieros_firewall.domain.decision.value_objects import FirewallDecision, ResolvedAction
from zieros_firewall.domain.shared.entity import Entity


class FirewallVerdict(Entity):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
        execution_id: uuid.UUID,
        overall_decision: FirewallDecision,
        actions_to_apply: list[ResolvedAction] | None = None,
        policies_evaluated: list[uuid.UUID] | None = None,
        policies_triggered: list[uuid.UUID] | None = None,
        rationale: list[str] | None = None,
        regulatory_basis: list[str] | None = None,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.execution_id = execution_id
        self.overall_decision = overall_decision
        self.actions_to_apply = actions_to_apply or []
        self.policies_evaluated = policies_evaluated or []
        self.policies_triggered = policies_triggered or []
        self.rationale = rationale or []
        self.regulatory_basis = regulatory_basis or []
        self.decided_at = datetime.now(UTC)

    @property
    def is_blocked(self) -> bool:
        return self.overall_decision == FirewallDecision.BLOCK

    @property
    def requires_protection(self) -> bool:
        return self.overall_decision == FirewallDecision.PROTECT
