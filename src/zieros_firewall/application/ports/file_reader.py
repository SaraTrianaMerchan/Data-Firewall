from __future__ import annotations

from abc import ABC, abstractmethod
from io import BytesIO
from typing import Any

from zieros_firewall.domain.ingestion.value_objects import FileType


class FileReader(ABC):
    @property
    @abstractmethod
    def supported_type(self) -> FileType: ...

    @abstractmethod
    def read(self, file_content: BytesIO) -> tuple[list[dict[str, Any]], list[str]]:
        """Returns (rows as list of dicts, column names)."""
        ...

    @abstractmethod
    def validate(self, file_content: BytesIO) -> None:
        """Raises InvalidFileError if file is invalid."""
        ...
