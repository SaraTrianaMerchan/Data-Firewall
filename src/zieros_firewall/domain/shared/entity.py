from __future__ import annotations

import uuid
from typing import Any


class Entity:
    def __init__(self, id: uuid.UUID | None = None) -> None:
        self.id = id or uuid.uuid4()

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Entity):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id})"
