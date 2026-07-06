from __future__ import annotations

from abc import ABC, abstractmethod

from zieros_firewall.domain.analysis.entities import AnalysisReport, SchemaProfile


class Classifier(ABC):
    @abstractmethod
    def classify(self, schema_profile: SchemaProfile, report: AnalysisReport) -> None: ...
