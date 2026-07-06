from __future__ import annotations

import uuid

from zieros_firewall.domain.decision.entities import FirewallVerdict
from zieros_firewall.domain.decision.value_objects import (
    MVP_DECISIONS,
    FirewallDecision,
    ResolvedAction,
)


class TestFirewallDecision:
    def test_mvp_decisions(self) -> None:
        assert FirewallDecision.ALLOW in MVP_DECISIONS
        assert FirewallDecision.BLOCK in MVP_DECISIONS
        assert FirewallDecision.PROTECT in MVP_DECISIONS
        assert len(MVP_DECISIONS) == 3

    def test_future_decisions_exist(self) -> None:
        assert FirewallDecision.ESCALATE not in MVP_DECISIONS
        assert FirewallDecision.REQUIRE_DPO not in MVP_DECISIONS


class TestFirewallVerdict:
    def _make_verdict(self, decision: FirewallDecision = FirewallDecision.ALLOW) -> FirewallVerdict:
        return FirewallVerdict(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            overall_decision=decision,
            rationale=["test rationale"],
        )

    def test_is_blocked(self) -> None:
        assert self._make_verdict(FirewallDecision.BLOCK).is_blocked is True
        assert self._make_verdict(FirewallDecision.ALLOW).is_blocked is False

    def test_requires_protection(self) -> None:
        assert self._make_verdict(FirewallDecision.PROTECT).requires_protection is True
        assert self._make_verdict(FirewallDecision.ALLOW).requires_protection is False

    def test_defaults(self) -> None:
        v = self._make_verdict()
        assert v.actions_to_apply == []
        assert v.policies_evaluated == []
        assert v.policies_triggered == []
        assert v.regulatory_basis == []
        assert v.decided_at is not None

    def test_with_actions(self) -> None:
        action = ResolvedAction(
            action_type="ANONYMIZE",
            target_columns=[0, 1],
            policy_id="pol-1",
        )
        v = FirewallVerdict(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            overall_decision=FirewallDecision.PROTECT,
            actions_to_apply=[action],
        )
        assert len(v.actions_to_apply) == 1
        assert v.actions_to_apply[0].target_columns == [0, 1]
