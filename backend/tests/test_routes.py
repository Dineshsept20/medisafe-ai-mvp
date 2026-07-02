"""
Tests for API routes.

Covers: /api/check, /api/history, /api/stats, /api/health,
/api/drugs/search edge cases.
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create a test client with isolated database and initialized tables."""
    test_db = tmp_path / "test_routes.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{test_db}")

    import importlib
    import app.config
    import app.database
    importlib.reload(app.config)
    importlib.reload(app.database)

    from app.main import app
    from app.database import create_tables, engine

    # Create tables before the test
    loop = asyncio.get_event_loop_policy().new_event_loop()
    loop.run_until_complete(create_tables())

    with TestClient(app) as c:
        yield c

    loop.run_until_complete(engine.dispose())
    loop.close()


class TestCheckEndpoint:
    def test_valid_check(self, client):
        mock_result = {
            "drug1": {"input": "Aspirin", "normalized": "Aspirin", "found": True},
            "drug2": {"input": "Tylenol", "normalized": "Acetaminophen", "found": True},
            "interaction": {
                "found": False,
                "severity": "none",
                "description": None,
                "source": "fallback",
            },
        }

        with patch("app.api.routes.drug_service.check_interaction", new_callable=AsyncMock, return_value=mock_result), \
             patch("app.api.routes.llm_service.generate_explanation", new_callable=AsyncMock, return_value="All clear."):
            response = client.post("/api/check", json={"drug1": "Aspirin", "drug2": "Tylenol"})
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "processing_time_ms" in data

    def test_missing_drug2(self, client):
        response = client.post("/api/check", json={"drug1": "Aspirin"})
        assert response.status_code == 422

    def test_empty_drug_name(self, client):
        response = client.post("/api/check", json={"drug1": "", "drug2": "Aspirin"})
        assert response.status_code == 422

    def test_internal_error(self, client):
        with patch("app.api.routes.drug_service.check_interaction", new_callable=AsyncMock, side_effect=RuntimeError("boom")):
            response = client.post("/api/check", json={"drug1": "A", "drug2": "B"})
        assert response.status_code == 500


class TestHistoryEndpoint:
    def test_empty_history(self, client):
        response = client.get("/api/history")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert data["total"] == 0

    def test_history_after_check(self, client):
        mock_result = {
            "drug1": {"input": "Aspirin", "normalized": "Aspirin", "found": True},
            "drug2": {"input": "Warfarin", "normalized": "Warfarin", "found": True},
            "interaction": {
                "found": True,
                "severity": "major",
                "description": "bleeding",
                "source": "fallback",
            },
        }

        with patch("app.api.routes.drug_service.check_interaction", new_callable=AsyncMock, return_value=mock_result), \
             patch("app.api.routes.llm_service.generate_explanation", new_callable=AsyncMock, return_value="Danger."):
            client.post("/api/check", json={"drug1": "Aspirin", "drug2": "Warfarin"})

        response = client.get("/api/history?limit=5")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    def test_history_limit(self, client):
        response = client.get("/api/history?limit=1")
        assert response.status_code == 200


class TestStatsEndpoint:
    def test_empty_stats(self, client):
        response = client.get("/api/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["total_checks"] == 0
        assert data["interactions_found"] == 0

    def test_stats_after_check(self, client):
        mock_result = {
            "drug1": {"input": "A", "normalized": "A", "found": True},
            "drug2": {"input": "B", "normalized": "B", "found": True},
            "interaction": {"found": True, "severity": "minor", "description": "x", "source": "f"},
        }

        with patch("app.api.routes.drug_service.check_interaction", new_callable=AsyncMock, return_value=mock_result), \
             patch("app.api.routes.llm_service.generate_explanation", new_callable=AsyncMock, return_value="ok"):
            client.post("/api/check", json={"drug1": "A", "drug2": "B"})

        response = client.get("/api/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["total_checks"] >= 1


class TestApiHealthEndpoint:
    def test_api_health(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "llm_provider" in data


class TestDrugSearchEdgeCases:
    def test_single_char_query(self, client):
        response = client.get("/api/drugs/search?q=a")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["suggestions"], list)

    def test_no_match(self, client):
        response = client.get("/api/drugs/search?q=zzzzzznotadrug")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0

    def test_limit_parameter(self, client):
        response = client.get("/api/drugs/search?q=a&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data["suggestions"]) <= 2
