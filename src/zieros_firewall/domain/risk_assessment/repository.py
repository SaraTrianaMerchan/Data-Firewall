from __future__ import annotations

import uuid
from abc import abstractmethod

from zieros_firewall.domain.risk_assessment.entities import RiskAssessment
from zieros_firewall.domain.shared.repository import Repository


class RiskAssessmentRepository(Repository[RiskAssessment]):  # type: ignore[type-var]
    @abstractmethod
    async def get_by_asset_id(self, asset_id: uuid.UUID) -> RiskAssessment | None: ...
