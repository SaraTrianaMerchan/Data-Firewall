from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from zieros_firewall.domain.ingestion.events import AssetIngested
from zieros_firewall.domain.ingestion.value_objects import (
    AssetMetadata,
    AssetStatus,
    ContentType,
    FileType,
    SHA256Hash,
    SourceType,
)
from zieros_firewall.domain.shared.aggregate_root import AggregateRoot
from zieros_firewall.domain.shared.value_object import ValueObject


@dataclass(frozen=True)
class ColumnDefinition(ValueObject):
    index: int
    name: str
    inferred_type: str
    null_count: int = 0
    unique_count: int = 0
    sample_values: list[str] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)


class InformationAsset(AggregateRoot):
    def __init__(
        self,
        *,
        id: uuid.UUID | None = None,
        file_name: str,
        file_type: FileType,
        file_hash: SHA256Hash,
        file_size_bytes: int,
        source_type: SourceType = SourceType.FILE,
        content_type: ContentType = ContentType.TABULAR,
        encoding: str | None = None,
        row_count: int | None = None,
        columns: list[ColumnDefinition] | None = None,
        metadata: AssetMetadata | None = None,
    ) -> None:
        super().__init__(id)
        self.file_name = file_name
        self.file_type = file_type
        self.file_hash = file_hash
        self.file_size_bytes = file_size_bytes
        self.source_type = source_type
        self.content_type = content_type
        self.encoding = encoding
        self.row_count = row_count
        self.columns = columns or []
        self.metadata = metadata
        self.status = AssetStatus.INGESTED
        self.ingested_at = datetime.now(UTC)
        self.completed_at: datetime | None = None

    def mark_processing(self) -> None:
        self.status = AssetStatus.PROCESSING

    def mark_completed(self) -> None:
        self.status = AssetStatus.COMPLETED
        self.completed_at = datetime.now(UTC)

    def mark_failed(self) -> None:
        self.status = AssetStatus.FAILED
        self.completed_at = datetime.now(UTC)

    def emit_ingested(self, correlation_id: uuid.UUID | None = None) -> None:
        self.register_event(
            AssetIngested(
                asset_id=self.id,
                file_type=self.file_type.value,
                file_hash=self.file_hash.value,
                row_count=self.row_count or 0,
                correlation_id=correlation_id,
            )
        )
