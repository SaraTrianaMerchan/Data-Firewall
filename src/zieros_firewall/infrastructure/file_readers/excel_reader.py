from __future__ import annotations

from io import BytesIO
from typing import Any

import openpyxl

from zieros_firewall.application.ports.file_reader import FileReader
from zieros_firewall.domain.ingestion.exceptions import InvalidFileError
from zieros_firewall.domain.ingestion.value_objects import FileType


class ExcelReader(FileReader):
    @property
    def supported_type(self) -> FileType:
        return FileType.XLSX

    def read(self, file_content: BytesIO) -> tuple[list[dict[str, Any]], list[str]]:
        self.validate(file_content)
        file_content.seek(0)
        wb = openpyxl.load_workbook(file_content, read_only=True, data_only=True)
        ws = wb.active
        if ws is None:
            raise InvalidFileError("Excel file has no active sheet")

        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if header_row is None:
            wb.close()
            return [], []

        columns = [str(h) if h is not None else f"column_{i}" for i, h in enumerate(header_row)]
        rows: list[dict[str, Any]] = []
        for row in rows_iter:
            rows.append(dict(zip(columns, row, strict=False)))

        wb.close()
        return rows, columns

    def validate(self, file_content: BytesIO) -> None:
        file_content.seek(0)
        try:
            wb = openpyxl.load_workbook(file_content, read_only=True)
            wb.close()
        except Exception as e:
            raise InvalidFileError(f"Invalid Excel file: {e}") from e
