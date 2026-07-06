from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from zieros_firewall.domain.protection.value_objects import ProtectionType


class ProtectionStrategy(ABC):
    @property
    @abstractmethod
    def protection_type(self) -> ProtectionType: ...

    @abstractmethod
    def protect(self, value: Any, **kwargs: Any) -> Any: ...

    @property
    def is_reversible(self) -> bool:
        return False
