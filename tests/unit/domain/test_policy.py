from __future__ import annotations

from zieros_firewall.domain.policy.entities import Policy, PolicyRule
from zieros_firewall.domain.policy.value_objects import (
    ActionType,
    ConditionOperator,
    PolicyAction,
    PolicyCondition,
)


def _make_rule(**kwargs) -> PolicyRule:
    defaults = {
        "condition": PolicyCondition(
            field="sensitivity_level",
            operator=ConditionOperator.EQUALS,
            value="RESTRICTED",
        ),
        "action": PolicyAction(type=ActionType.BLOCK),
    }
    defaults.update(kwargs)
    return PolicyRule(**defaults)


def _make_policy(**kwargs) -> Policy:
    defaults = {
        "name": "test_policy",
        "description": "A test policy",
        "priority": 100,
        "rules": [_make_rule()],
    }
    defaults.update(kwargs)
    return Policy(**defaults)


class TestPolicyRule:
    def test_creation(self) -> None:
        rule = _make_rule(regulatory_reference="RGPD Art. 9")
        assert rule.enabled is True
        assert rule.regulatory_reference == "RGPD Art. 9"
        assert rule.condition.field == "sensitivity_level"
        assert rule.action.type == ActionType.BLOCK


class TestPolicy:
    def test_creation_defaults(self) -> None:
        policy = _make_policy()
        assert policy.enabled is True
        assert policy.version == 1
        assert len(policy.rules) == 1

    def test_add_rule_bumps_version(self) -> None:
        policy = _make_policy()
        new_rule = _make_rule(
            condition=PolicyCondition(
                field="risk_level",
                operator=ConditionOperator.EQUALS,
                value="CRITICAL",
            ),
            action=PolicyAction(type=ActionType.ANONYMIZE),
        )
        policy.add_rule(new_rule)
        assert len(policy.rules) == 2
        assert policy.version == 2

    def test_disable_enable(self) -> None:
        policy = _make_policy()
        policy.disable()
        assert policy.enabled is False
        assert policy.version == 2
        policy.enable()
        assert policy.enabled is True
        assert policy.version == 3

    def test_is_aggregate_root(self) -> None:
        policy = _make_policy()
        assert hasattr(policy, "collect_events")
