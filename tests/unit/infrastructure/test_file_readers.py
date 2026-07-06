from __future__ import annotations

import csv
import io
from io import BytesIO

import pytest

from zieros_firewall.domain.ingestion.exceptions import InvalidFileError
from zieros_firewall.infrastructure.file_readers.csv_reader import CsvReader
from zieros_firewall.infrastructure.file_readers.excel_reader import ExcelReader


class TestCsvReader:
    def _make_csv(self, rows: list[list[str]]) -> BytesIO:
        buf = io.StringIO()
        writer = csv.writer(buf)
        for row in rows:
            writer.writerow(row)
        return BytesIO(buf.getvalue().encode("utf-8"))

    def test_read_simple(self) -> None:
        content = self._make_csv(
            [
                ["nombre", "email", "dni"],
                ["Ana García", "ana@test.com", "12345678Z"],
                ["Luis Pérez", "luis@test.com", "87654321X"],
            ]
        )
        reader = CsvReader()
        rows, columns = reader.read(content)
        assert columns == ["nombre", "email", "dni"]
        assert len(rows) == 2
        assert rows[0]["nombre"] == "Ana García"
        assert rows[1]["email"] == "luis@test.com"

    def test_validate_empty_raises(self) -> None:
        with pytest.raises(InvalidFileError, match="empty"):
            CsvReader().validate(BytesIO(b""))

    def test_validate_invalid_encoding(self) -> None:
        with pytest.raises(InvalidFileError, match="encoding"):
            CsvReader().validate(BytesIO(b"\xff\xfe"))

    def test_supported_type(self) -> None:
        from zieros_firewall.domain.ingestion.value_objects import FileType

        assert CsvReader().supported_type == FileType.CSV


class TestExcelReader:
    def _make_xlsx(self, rows: list[list[str | int | None]]) -> BytesIO:
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        for row in rows:
            ws.append(row)
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf

    def test_read_simple(self) -> None:
        content = self._make_xlsx(
            [
                ["nombre", "edad", "email"],
                ["Ana", 30, "ana@test.com"],
                ["Luis", 25, "luis@test.com"],
            ]
        )
        reader = ExcelReader()
        rows, columns = reader.read(content)
        assert columns == ["nombre", "edad", "email"]
        assert len(rows) == 2
        assert rows[0]["nombre"] == "Ana"
        assert rows[0]["edad"] == 30

    def test_read_empty_header(self) -> None:
        content = self._make_xlsx(
            [
                ["col_a", None, "col_c"],
                ["val", "val2", "val3"],
            ]
        )
        reader = ExcelReader()
        rows, columns = reader.read(content)
        assert columns[1] == "column_1"

    def test_validate_invalid_file(self) -> None:
        with pytest.raises(InvalidFileError, match="Invalid Excel"):
            ExcelReader().validate(BytesIO(b"not an excel file"))

    def test_supported_type(self) -> None:
        from zieros_firewall.domain.ingestion.value_objects import FileType

        assert ExcelReader().supported_type == FileType.XLSX
