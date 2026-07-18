from __future__ import annotations

import asyncio
import csv
import io
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from zieros_firewall.adapters.api.app import create_app
from zieros_firewall.infrastructure.config.settings import settings
from zieros_firewall.infrastructure.persistence.sqlalchemy.analysis_store import (
    SqlAlchemyAnalysisStore,
)
from zieros_firewall.infrastructure.persistence.sqlalchemy.models import Base

AUTH = {"X-API-Key": settings.api_key}


def _csv_bytes(rows: list[list[str]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8")


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/api.db", poolclass=NullPool)

    async def _init() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init())
    store = SqlAlchemyAnalysisStore(async_sessionmaker(engine, expire_on_commit=False))
    app = create_app(store=store)
    with TestClient(app) as test_client:
        yield test_client


class TestAuth:
    def test_missing_api_key_rejected(self, client: TestClient) -> None:
        response = client.get("/api/v1/assets")
        assert response.status_code == 401

    def test_wrong_api_key_rejected(self, client: TestClient) -> None:
        response = client.get("/api/v1/assets", headers={"X-API-Key": "wrong-key"})
        assert response.status_code == 401

    def test_health_needs_no_auth(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestAnalyzeEndpoint:
    def test_analyze_csv_with_pii(self, client: TestClient) -> None:
        content = _csv_bytes(
            [
                ["nombre", "email", "dni"],
                ["Ana", "ana@empresa.com", "12345678Z"],
            ]
        )
        response = client.post(
            "/api/v1/assets/analyze",
            headers=AUTH,
            files={"file": ("clientes.csv", content, "text/csv")},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "COMPLETED"
        assert body["report"]["total_findings"] >= 2
        assert body["report"]["sensitivity_level"] in ("CONFIDENTIAL", "RESTRICTED")
        assert "RGPD" in body["report"]["regulatory_flags"]
        assert body["pipeline"]["status"] == "COMPLETED"
        for finding in body["report"]["findings"]:
            assert "12345678Z" not in (finding["sample_match"] or "")

    def test_analyze_clean_csv(self, client: TestClient) -> None:
        content = _csv_bytes([["producto", "stock"], ["Widget", "10"]])
        response = client.post(
            "/api/v1/assets/analyze",
            headers=AUTH,
            files={"file": ("productos.csv", content, "text/csv")},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["report"]["total_findings"] == 0
        assert body["report"]["sensitivity_level"] == "PUBLIC"
        assert body["risk"]["overall_risk"] == "LOW"

    def test_unsupported_extension_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/assets/analyze",
            headers=AUTH,
            files={"file": ("data.pdf", b"%PDF-1.4", "application/pdf")},
        )
        assert response.status_code == 415

    def test_empty_file_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/api/v1/assets/analyze",
            headers=AUTH,
            files={"file": ("empty.csv", b"", "text/csv")},
        )
        assert response.status_code == 400

    def test_analyze_requires_auth(self, client: TestClient) -> None:
        content = _csv_bytes([["a"], ["1"]])
        response = client.post(
            "/api/v1/assets/analyze",
            files={"file": ("a.csv", content, "text/csv")},
        )
        assert response.status_code == 401


class TestQueryEndpoints:
    def _upload(self, client: TestClient) -> str:
        content = _csv_bytes([["email"], ["ana@test.com"]])
        response = client.post(
            "/api/v1/assets/analyze",
            headers=AUTH,
            files={"file": ("emails.csv", content, "text/csv")},
        )
        assert response.status_code == 201
        asset_id: str = response.json()["asset_id"]
        return asset_id

    def test_list_assets(self, client: TestClient) -> None:
        self._upload(client)
        response = client.get("/api/v1/assets", headers=AUTH)
        assert response.status_code == 200
        assets = response.json()
        assert len(assets) == 1
        assert assets[0]["file_name"] == "emails.csv"

    def test_get_report_by_id(self, client: TestClient) -> None:
        asset_id = self._upload(client)
        response = client.get(f"/api/v1/assets/{asset_id}", headers=AUTH)
        assert response.status_code == 200
        body = response.json()
        assert body["asset_id"] == asset_id
        assert body["report"]["total_findings"] >= 1

    def test_get_missing_asset_404(self, client: TestClient) -> None:
        response = client.get("/api/v1/assets/00000000-0000-0000-0000-000000000000", headers=AUTH)
        assert response.status_code == 404
