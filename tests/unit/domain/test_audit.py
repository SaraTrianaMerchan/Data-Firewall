from __future__ import annotations

import uuid

from zieros_firewall.domain.audit.entities import AuditEntry
from zieros_firewall.domain.audit.value_objects import AuditOutcome


class TestAuditEntry:
    def test_creation_with_defaults(self) -> None:
        entry = AuditEntry(
            event_type="asset_ingested",
            action="ingest",
            component="ingestion_service",
        )
        assert entry.asset_id is None
        assert entry.execution_id is None
        assert entry.actor == "system"
        assert entry.outcome == AuditOutcome.SUCCESS
        assert entry.details == {}
        assert entry.created_at is not None

    def test_nullable_asset_id(self) -> None:
        entry = AuditEntry(
            asset_id=None,
            event_type="system_event",
            action="startup",
            component="system",
        )
        assert entry.asset_id is None

    def test_with_all_fields(self) -> None:
        asset_id = uuid.uuid4()
        exec_id = uuid.uuid4()
        entry = AuditEntry(
            asset_id=asset_id,
            execution_id=exec_id,
            event_type="verdict_issued",
            actor="policy_engine",
            action="evaluate",
            component="decision_service",
            details={"decision": "BLOCK"},
            duration_ms=42,
            outcome=AuditOutcome.SUCCESS,
        )
        assert entry.asset_id == asset_id
        assert entry.duration_ms == 42
        assert entry.details["decision"] == "BLOCK"

    def test_is_aggregate_root(self) -> None:
        entry = AuditEntry(
            event_type="test",
            action="test",
            component="test",
        )
        assert hasattr(entry, "collect_events")
