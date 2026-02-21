"""
Pytest configuration for MediSafe AI MVP tests.
"""

import pytest
import asyncio
import sys
import os
import tempfile

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
def setup_test_env(monkeypatch, tmp_path):
    """Set up test environment variables."""
    # Use temp directory for test database
    test_db = tmp_path / "test_interactions.db"
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{test_db}")
