from __future__ import annotations

import uuid

from zieros_firewall.domain.protection.entities import AppliedProtection, ProtectedAsset
from zieros_firewall.domain.protection.value_objects import ProtectionType


class TestProtectedAsset:
    def test_creation(self) -> None:
        pa = ProtectedAsset(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
        )
        assert pa.protections_applied == []
        assert pa.protected_data == []
        assert pa.total_protections == 0

    def test_with_protections(self) -> None:
        protection = AppliedProtection(
            column_index=0,
            column_name="dni",
            protection_type=ProtectionType.ANONYMIZE,
            rows_affected=100,
        )
        pa = ProtectedAsset(
            asset_id=uuid.uuid4(),
            execution_id=uuid.uuid4(),
            protections_applied=[protection],
        )
        assert pa.total_protections == 1
        assert pa.protections_applied[0].protection_type == ProtectionType.ANONYMIZE
