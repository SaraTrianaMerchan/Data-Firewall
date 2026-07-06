from __future__ import annotations

import hashlib
from io import BytesIO
from typing import Any

from zieros_firewall.application.ports.file_reader import FileReader
from zieros_firewall.domain.ingestion.entities import InformationAsset
from zieros_firewall.domain.ingestion.exceptions import UnsupportedFileTypeError
from zieros_firewall.domain.ingestion.value_objects import FileType, SHA256Hash
from zieros_firewall.infrastructure.observability.logging import get_logger

logger = get_logger(__name__)


class IngestionService:
    def __init__(self, readers: list[FileReader]) -> None:
        self._readers = {r.supported_type: r for r in readers}

    def ingest(
        self, *, file_name: str, file_type: FileType, file_content: BytesIO
    ) -> tuple[InformationAsset, list[dict[str, Any]], list[str]]:
        reader = self._readers.get(file_type)
        if reader is None:
            raise UnsupportedFileTypeError(file_type.value)

        file_content.seek(0)
        file_bytes = file_content.read()
        file_hash = SHA256Hash(hashlib.sha256(file_bytes).hexdigest())
        file_size = len(file_bytes)

        file_content.seek(0)
        rows, columns = reader.read(file_content)

        asset = InformationAsset(
            file_name=file_name,
            file_type=file_type,
            file_hash=file_hash,
            file_size_bytes=file_size,
            row_count=len(rows),
        )
        asset.emit_ingested()

        logger.info(
            "asset_ingested",
            asset_id=str(asset.id),
            file_name=file_name,
            file_type=file_type.value,
            rows=len(rows),
            columns=len(columns),
        )
        return asset, rows, columns
