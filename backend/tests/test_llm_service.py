"""
Tests for the LLM explanation service.

Covers: MockLLMProvider (all severity branches), OllamaLLMProvider,
GroqLLMProvider, and the LLMService router/fallback logic.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from app.services.llm_service import (
    MockLLMProvider,
    OllamaLLMProvider,
    GroqLLMProvider,
    LLMService,
)


# ---- MockLLMProvider ----

class TestMockLLMProvider:
    @pytest.fixture
    def provider(self):
        return MockLLMProvider()

    @pytest.mark.asyncio
    async def test_major_severity(self, provider):
        result = await provider.generate_explanation(
            "Aspirin", "Warfarin",
            {"severity": "major", "description": "Increased bleeding risk"},
        )
        assert "WARNING" in result
        assert "bleeding" in result.lower()

    @pytest.mark.asyncio
    async def test_major_blood_pressure(self, provider):
        result = await provider.generate_explanation(
            "Ibuprofen", "Lisinopril",
            {"severity": "major", "description": "antihypertensive effect reduced"},
        )
        assert "blood pressure" in result.lower()

    @pytest.mark.asyncio
    async def test_moderate_nsaid(self, provider):
        result = await provider.generate_explanation(
            "Ibuprofen", "Lisinopril",
            {"severity": "moderate", "description": "NSAID may reduce efficacy"},
        )
        assert "Caution" in result

    @pytest.mark.asyncio
    async def test_moderate_stomach(self, provider):
        result = await provider.generate_explanation(
            "Aspirin", "Ibuprofen",
            {"severity": "moderate", "description": "Gastrointestinal bleeding risk"},
        )
        assert "stomach" in result.lower()

    @pytest.mark.asyncio
    async def test_minor_severity(self, provider):
        result = await provider.generate_explanation(
            "DrugA", "DrugB",
            {"severity": "minor", "description": "Minimal effect"},
        )
        assert "Low Risk" in result

    @pytest.mark.asyncio
    async def test_no_interaction(self, provider):
        result = await provider.generate_explanation(
            "VitaminC", "Zinc",
            {"severity": "none", "description": None},
        )
        assert "Good News" in result

    @pytest.mark.asyncio
    async def test_unknown_severity(self, provider):
        result = await provider.generate_explanation(
            "A", "B",
            {"severity": "unknown", "description": ""},
        )
        assert "Good News" in result or "No significant" in result


# ---- OllamaLLMProvider ----

class TestOllamaLLMProvider:
    @pytest.fixture
    def provider(self):
        return OllamaLLMProvider()

    @pytest.mark.asyncio
    async def test_success(self, provider):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"response": "Take care with these drugs."}

        mock_client = AsyncMock()
        mock_client.post.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await provider.generate_explanation(
                "Aspirin", "Warfarin",
                {"severity": "major", "description": "bleeding"},
            )
        assert result == "Take care with these drugs."

    @pytest.mark.asyncio
    async def test_non_200_falls_back_to_mock(self, provider):
        mock_resp = MagicMock()
        mock_resp.status_code = 500

        mock_client = AsyncMock()
        mock_client.post.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await provider.generate_explanation(
                "Aspirin", "Warfarin",
                {"severity": "major", "description": "bleeding"},
            )
        assert "WARNING" in result

    @pytest.mark.asyncio
    async def test_exception_falls_back_to_mock(self, provider):
        mock_client = AsyncMock()
        mock_client.post.side_effect = httpx.ConnectError("offline")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await provider.generate_explanation(
                "Aspirin", "Warfarin",
                {"severity": "major", "description": "bleeding"},
            )
        assert "WARNING" in result


# ---- GroqLLMProvider ----

class TestGroqLLMProvider:
    @pytest.fixture
    def provider(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.groq_api_key = "test-key"
            mock_settings.groq_model = "llama-3.1-8b-instant"
            p = GroqLLMProvider()
        return p

    @pytest.mark.asyncio
    async def test_success(self, provider):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [{"message": {"content": "Groq explanation."}}]
        }

        mock_client = AsyncMock()
        mock_client.post.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await provider.generate_explanation(
                "Aspirin", "Warfarin",
                {"severity": "major", "description": "bleeding"},
            )
        assert result == "Groq explanation."

    @pytest.mark.asyncio
    async def test_non_200_falls_back(self, provider):
        mock_resp = MagicMock()
        mock_resp.status_code = 429

        mock_client = AsyncMock()
        mock_client.post.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await provider.generate_explanation(
                "A", "B", {"severity": "minor", "description": "x"},
            )
        assert "Low Risk" in result

    @pytest.mark.asyncio
    async def test_exception_falls_back(self, provider):
        mock_client = AsyncMock()
        mock_client.post.side_effect = httpx.ConnectError("fail")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await provider.generate_explanation(
                "A", "B", {"severity": "minor", "description": "x"},
            )
        assert "Low Risk" in result

    @pytest.mark.asyncio
    async def test_no_api_key_falls_back(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.groq_api_key = ""
            mock_settings.groq_model = "llama-3.1-8b-instant"
            provider = GroqLLMProvider()
        result = await provider.generate_explanation(
            "A", "B", {"severity": "none", "description": ""},
        )
        assert "Good News" in result


# ---- LLMService (provider routing) ----

class TestLLMService:
    def test_default_provider_is_mock(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.llm_provider = "mock"
            svc = LLMService()
        assert isinstance(svc.provider, MockLLMProvider)

    def test_ollama_provider(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.llm_provider = "ollama"
            mock_settings.ollama_base_url = "http://localhost:11434"
            mock_settings.ollama_model = "llama3.1:8b"
            svc = LLMService()
        assert isinstance(svc.provider, OllamaLLMProvider)

    def test_groq_provider(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.llm_provider = "groq"
            mock_settings.groq_api_key = "key"
            mock_settings.groq_model = "llama-3.1-8b-instant"
            svc = LLMService()
        assert isinstance(svc.provider, GroqLLMProvider)

    def test_openai_falls_back_to_mock(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.llm_provider = "openai"
            svc = LLMService()
        assert isinstance(svc.provider, MockLLMProvider)

    @pytest.mark.asyncio
    async def test_generate_explanation_delegates(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.llm_provider = "mock"
            svc = LLMService()
        result = await svc.generate_explanation(
            "Aspirin", "Warfarin",
            {"severity": "major", "description": "bleeding"},
        )
        assert "WARNING" in result

    @pytest.mark.asyncio
    async def test_generate_explanation_catches_error(self):
        with patch("app.services.llm_service.settings") as mock_settings:
            mock_settings.llm_provider = "mock"
            svc = LLMService()

        svc.provider = AsyncMock()
        svc.provider.generate_explanation.side_effect = RuntimeError("boom")

        result = await svc.generate_explanation(
            "A", "B", {"severity": "none", "description": ""},
        )
        assert "Good News" in result
