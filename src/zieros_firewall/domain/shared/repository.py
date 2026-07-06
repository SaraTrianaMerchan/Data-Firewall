from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from zieros_firewall.domain.shared.aggregate_root import AggregateRoot

T = TypeVar("T", bound=AggregateRoot)


class Repository(ABC, Generic[T]):
    @abstractmethod
    async def save(self, entity: T) -> None: ...

    @abstractmethod
    async def get_by_id(self, id: uuid.UUID) -> T | None: ...
