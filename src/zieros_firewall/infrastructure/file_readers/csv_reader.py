from __future__ import annotations

import csv
import io
from io import BytesIO
from typing import Any

from zieros_firewall.application.ports.file_reader import FileReader
from zieros_firewall.domain.ingestion.exceptions import InvalidFileError
from zieros_firewall.domain.ingestion.value_objects import FileType


class CsvReader(FileReader):
    @property
    def supported_type(self) -> FileType:
        return FileType.CSV

    def read(self, file_content: BytesIO) -> tuple[list[dict[str, Any]], list[str]]:
        self.validate(file_content)
        file_content.seek(0)
        text = file_content.read().decode("utf-8")
        reader = csv.DictReader(io.StringIO(text))
        columns = reader.fieldnames or []
        rows: list[dict[str, Any]] = list(reader)
        return rows, list(columns)

    def validate(self, file_content: BytesIO) -> None:
        file_content.seek(0)
        try:
            text = file_content.read().decode("utf-8")
            reader = csv.reader(io.StringIO(text))
            header = next(reader, None)
            if header is None:
                raise InvalidFileError("CSV file is empty")
        except UnicodeDecodeError as e:
            raise InvalidFileError(f"Invalid CSV encoding: {e}") from e
