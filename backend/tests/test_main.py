"""
Tests for the main FastAPI application.

Covers: root endpoint, health endpoint, error handlers.
"""

import asyncio
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_main.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{test_db}")

    import importlib
    import app.config
    import app.database
    importlib.reload(app.config)
    importlib.reload(app.database)

    from app.main import app
    from app.database import create_tables, engine

    loop = asyncio.get_event_loop_policy().new_event_loop()
    loop.run_until_complete(create_tables())

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c

    loop.run_until_complete(engine.dispose())
    loop.close()


class TestRootEndpoint:
    def test_root_returns_welcome(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data


class TestHealthEndpoint:
    def test_health(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestErrorHandlers:
    def test_value_error_returns_400(self, client):
        from app.main import app

        @app.get("/test-value-error")
        async def raise_value_error():
            raise ValueError("bad input")

        response = client.get("/test-value-error")
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "bad input" in data["detail"]

    def test_generic_exception_returns_500(self, client):
        from app.main import app

        @app.get("/test-generic-error")
        async def raise_generic_error():
            raise RuntimeError("something broke")

        response = client.get("/test-generic-error")
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
