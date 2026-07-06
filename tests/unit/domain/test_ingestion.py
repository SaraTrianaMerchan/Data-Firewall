from __future__ import annotations

import uuid

import pytest

from zieros_firewall.domain.ingestion.entities import ColumnDefinition, InformationAsset
from zieros_firewall.domain.ingestion.events import AssetIngested
from zieros_firewall.domain.ingestion.value_objects import (
    AssetMetadata,
    AssetStatus,
    ContentType,
    FileType,
    SHA256Hash,
    SourceType,
)


class TestSHA256Hash:
    def test_valid_hash(self) -> None:
        h = SHA256Hash("a" * 64)
        assert h.value == "a" * 64

    def test_invalid_length_raises(self) -> None:
        with pytest.raises(ValueError, match="64 characters"):
            SHA256Hash("short")

    def test_equality(self) -> None:
        assert SHA256Hash("a" * 64) == SHA256Hash("a" * 64)
        assert SHA256Hash("a" * 64) != SHA256Hash("b" * 64)


class TestAssetMetadata:
    def test_defaults(self) -> None:
        m = AssetMetadata(original_filename="test.csv")
        assert m.mime_type is None
        assert m.extra == {}


class TestColumnDefinition:
    def test_frozen(self) -> None:
        col = ColumnDefinition(index=0, name="col", inferred_type="str")
        with pytest.raises(AttributeError):
            col.name = "other"  # type: ignore[misc]


class TestInformationAsset:
    def _make_asset(self, **kwargs) -> InformationAsset:
        defaults = {
            "file_name": "data.xlsx",
            "file_type": FileType.XLSX,
            "file_hash": SHA256Hash("a" * 64),
            "file_size_bytes": 2048,
        }
        defaults.update(kwargs)
        return InformationAsset(**defaults)

    def test_creation_defaults(self) -> None:
        asset = self._make_asset()
        assert asset.status == AssetStatus.INGESTED
        assert asset.source_type == SourceType.FILE
        assert asset.content_type == ContentType.TABULAR
        assert asset.columns == []
        assert asset.ingested_at is not None

    def test_mark_processing(self) -> None:
        asset = self._make_asset()
        asset.mark_processing()
        assert asset.status == AssetStatus.PROCESSING

    def test_mark_completed(self) -> None:
        asset = self._make_asset()
        asset.mark_completed()
        assert asset.status == AssetStatus.COMPLETED
        assert asset.completed_at is not None

    def test_mark_failed(self) -> None:
        asset = self._make_asset()
        asset.mark_failed()
        assert asset.status == AssetStatus.FAILED
        assert asset.completed_at is not None

    def test_emit_ingested_registers_event(self) -> None:
        asset = self._make_asset(row_count=50)
        correlation = uuid.uuid4()
        asset.emit_ingested(correlation_id=correlation)
        events = asset.collect_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, AssetIngested)
        assert event.asset_id == asset.id
        assert event.row_count == 50
        assert event.correlation_id == correlation

    def test_is_aggregate_root(self) -> None:
        asset = self._make_asset()
        assert hasattr(asset, "register_event")
        assert hasattr(asset, "collect_events")
