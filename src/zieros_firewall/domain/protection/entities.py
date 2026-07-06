from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from zieros_firewall.domain.protection.value_objects import ProtectionType
from zieros_firewall.domain.shared.entity import Entity


@dataclass
class AppliedProtection:
    column_index: int
    column_name: str
    protection_type: ProtectionType
    rows_affected: int
    parameters: dict[str, Any] = field(default_factory=dict)


class ProtectedAsset(Entity):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        asset_id: uuid.UUID,
        execution_id: uuid.UUID,
        protections_applied: list[AppliedProtection] | None = None,
        protected_data: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(id)
        self.asset_id = asset_id
        self.execution_id = execution_id
        self.protections_applied = protections_applied or []
        self.protected_data = protected_data or []
        self.protected_at = datetime.now(UTC)

    @property
    def total_protections(self) -> int:
        return len(self.protections_applied)
