from __future__ import annotations

import uuid
from abc import ABC, abstractmethod

from zieros_firewall.domain.analysis.entities import AnalysisReport
from zieros_firewall.domain.risk_assessment.entities import RiskAssessment


class RiskEngine(ABC):
    @abstractmethod
    def assess(self, report: AnalysisReport, execution_id: uuid.UUID) -> RiskAssessment: ...
