from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from zieros_firewall.domain.analysis.value_objects import RegulatoryFlag, SensitivityLevel
from zieros_firewall.domain.passport.entities import DataPassport, PassportHistoryEntry
from zieros_firewall.domain.passport.value_objects import CustodyEntry
from zieros_firewall.domain.risk_assessment.value_objects import RiskLevel


def _make_passport(**kwargs) -> DataPassport:
    defaults = {
        "asset_id": uuid.uuid4(),
        "execution_id": uuid.uuid4(),
        "asset_hash": "a" * 64,
        "asset_type": "XLSX",
        "sensitivity_level": SensitivityLevel.CONFIDENTIAL,
        "risk_level": RiskLevel.MEDIUM,
        "trust_score_value": 85.0,
        "regulatory_compliance": [RegulatoryFlag.RGPD],
    }
    defaults.update(kwargs)
    return DataPassport(**defaults)


class TestDataPassport:
    def test_creation(self) -> None:
        passport = _make_passport()
        assert passport.version == 1
        assert passport.custody_chain == []
        assert passport.score_history == []
        assert passport.history == []
        assert passport.is_expired is False

    def test_is_expired(self) -> None:
        passport = _make_passport(expiry_days=0)
        passport.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        assert passport.is_expired is True

    def test_add_custody_entry(self) -> None:
        passport = _make_passport()
        entry = CustodyEntry(
            actor="pipeline",
            action="analysis",
            timestamp=datetime.now(UTC),
        )
        passport.add_custody_entry(entry)
        assert len(passport.custody_chain) == 1

    def test_add_history_entry(self) -> None:
        passport = _make_passport()
        entry = PassportHistoryEntry(action="created", details={"source": "pipeline"})
        passport.add_history_entry(entry)
        assert len(passport.history) == 1
        assert passport.history[0].performed_at is not None

    def test_is_aggregate_root(self) -> None:
        passport = _make_passport()
        assert hasattr(passport, "collect_events")
