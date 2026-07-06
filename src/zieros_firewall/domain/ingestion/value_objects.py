from __future__ import annotations

from enum import Enum

from zieros_firewall.domain.shared.value_object import ValueObject


class FileType(str, Enum):
    XLSX = "XLSX"
    CSV = "CSV"


class SourceType(str, Enum):
    FILE = "FILE"
    API = "API"
    STREAM = "STREAM"
    QUERY = "QUERY"


class ContentType(str, Enum):
    TABULAR = "TABULAR"
    TEXT = "TEXT"
    STRUCTURED = "STRUCTURED"
    BINARY = "BINARY"


class AssetStatus(str, Enum):
    INGESTED = "INGESTED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class SHA256Hash(ValueObject):
    def __init__(self, value: str) -> None:
        if len(value) != 64:
            msg = "SHA256 hash must be 64 characters"
            raise ValueError(msg)
        self.value = value


class AssetMetadata(ValueObject):
    def __init__(
        self,
        *,
        original_filename: str,
        mime_type: str | None = None,
        extra: dict[str, str] | None = None,
    ) -> None:
        self.original_filename = original_filename
        self.mime_type = mime_type
        self.extra = extra or {}
