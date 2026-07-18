from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import Any

from zieros_firewall.domain.analysis.entities import SensitiveDataFinding


class Detector(ABC):
    @property
    @abstractmethod
    def detector_id(self) -> str: ...

    @abstractmethod
    def detect(
        self,
        cell_value: Any,
        column_name: str,
        column_index: int,
        row_index: int,
        asset_id: uuid.UUID,
    ) -> list[SensitiveDataFinding]: ...

    @property
    @abstractmethod
    def supported_types(self) -> list[str]: ...
