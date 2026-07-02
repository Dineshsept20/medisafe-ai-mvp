"""
Tests for the drug interaction service.

Covers the uncovered paths: normalize_drug_name (RxNorm API branch,
timeout, error), check_fda_interaction, _search_drug_label,
_extract_relevant_text, _combine_interactions.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from app.services.drug_service import DrugInteractionService


@pytest.fixture
def service():
    return DrugInteractionService()


# ---- normalize_drug_name ----

class TestNormalizeDrugName:
    @pytest.mark.asyncio
    async def test_local_mapping(self, service):
        result = await service.normalize_drug_name("Advil")
        assert result["normalized"] == "ibuprofen"
        assert result["source"] == "local_mapping"

    @pytest.mark.asyncio
    async def test_rxnorm_with_generic(self, service):
        rxcui_resp = MagicMock()
        rxcui_resp.status_code = 200
        rxcui_resp.json.return_value = {"idGroup": {"rxnormId": ["12345"]}}

        related_resp = MagicMock()
        related_resp.status_code = 200
        related_resp.json.return_value = {
            "relatedGroup": {
                "conceptGroup": [
                    {"conceptProperties": [{"name": "Ibuprofen"}]}
                ]
            }
        }

        mock_client = AsyncMock()
        mock_client.get.side_effect = [rxcui_resp, related_resp]
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await service.normalize_drug_name("SomeBrand")
        assert result["normalized"] == "ibuprofen"
        assert result["source"] == "rxnorm"

    @pytest.mark.asyncio
    async def test_rxnorm_no_generic_uses_name(self, service):
        rxcui_resp = MagicMock()
        rxcui_resp.status_code = 200
        rxcui_resp.json.return_value = {
            "idGroup": {"rxnormId": "12345", "name": "SomeDrug"}
        }

        related_resp = MagicMock()
        related_resp.status_code = 200
        related_resp.json.return_value = {
            "relatedGroup": {"conceptGroup": []}
        }

        mock_client = AsyncMock()
        mock_client.get.side_effect = [rxcui_resp, related_resp]
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await service.normalize_drug_name("SomeBrand")
        assert result["normalized"] == "somedrug"
        assert result["source"] == "rxnorm"

    @pytest.mark.asyncio
    async def test_rxnorm_not_found(self, service):
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {"idGroup": {}}

        mock_client = AsyncMock()
        mock_client.get.return_value = resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await service.normalize_drug_name("FakeDrug123")
        assert result["found"] is False
        assert result["source"] == "fallback"

    @pytest.mark.asyncio
    async def test_timeout_returns_fallback(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.TimeoutException("timeout")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await service.normalize_drug_name("SomeDrug")
        assert result["source"] == "fallback"
        assert result["found"] is False

    @pytest.mark.asyncio
    async def test_generic_exception_returns_fallback(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = RuntimeError("unexpected")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await service.normalize_drug_name("SomeDrug")
        assert result["source"] == "fallback"


# ---- check_fda_interaction ----

class TestCheckFdaInteraction:
    @pytest.mark.asyncio
    async def test_interaction_found(self, service):
        label_result = {
            "description": "increased bleeding risk",
            "severity": "major",
            "source_drug": "aspirin",
        }
        with patch.object(service, "_search_drug_label", side_effect=[label_result, None]):
            result = await service.check_fda_interaction("aspirin", "warfarin")
        assert result["found"] is True
        assert result["severity"] == "major"
        assert result["source"] == "OpenFDA"

    @pytest.mark.asyncio
    async def test_no_interaction_found(self, service):
        with patch.object(service, "_search_drug_label", return_value=None):
            result = await service.check_fda_interaction("vitamin_c", "zinc")
        assert result["found"] is False
        assert result["source"] == "OpenFDA"

    @pytest.mark.asyncio
    async def test_timeout_uses_fallback(self, service):
        with patch.object(service, "_search_drug_label", side_effect=httpx.TimeoutException("t")):
            result = await service.check_fda_interaction("aspirin", "warfarin")
        assert result["source"] == "fallback_database"

    @pytest.mark.asyncio
    async def test_exception_uses_fallback(self, service):
        with patch.object(service, "_search_drug_label", side_effect=RuntimeError("err")):
            result = await service.check_fda_interaction("aspirin", "warfarin")
        assert result["source"] == "fallback_database"


# ---- _search_drug_label ----

class TestSearchDrugLabel:
    @pytest.mark.asyncio
    async def test_found_in_generic_search(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "results": [{
                "drug_interactions": [
                    "Warfarin increases bleeding risk when used with aspirin."
                ]
            }]
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        result = await service._search_drug_label(mock_client, "aspirin", "warfarin")
        assert result is not None
        assert "severity" in result

    @pytest.mark.asyncio
    async def test_not_found_tries_brand_search(self, service):
        no_result_resp = MagicMock()
        no_result_resp.status_code = 200
        no_result_resp.json.return_value = {"results": []}

        brand_resp = MagicMock()
        brand_resp.status_code = 200
        brand_resp.json.return_value = {
            "results": [{
                "drug_interactions": [
                    "Warfarin: increased bleeding risk with aspirin."
                ]
            }]
        }

        mock_client = AsyncMock()
        mock_client.get.side_effect = [no_result_resp, brand_resp]

        result = await service._search_drug_label(mock_client, "aspirin", "warfarin")
        assert result is not None

    @pytest.mark.asyncio
    async def test_drug_not_mentioned_in_text(self, service):
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {
            "results": [{"drug_interactions": ["No relevant text here."]}]
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = resp

        result = await service._search_drug_label(mock_client, "aspirin", "warfarin")
        assert result is None

    @pytest.mark.asyncio
    async def test_no_results_at_all(self, service):
        resp = MagicMock()
        resp.status_code = 404

        mock_client = AsyncMock()
        mock_client.get.return_value = resp

        result = await service._search_drug_label(mock_client, "aspirin", "warfarin")
        assert result is None

    @pytest.mark.asyncio
    async def test_exception_returns_none(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.ConnectError("fail")

        result = await service._search_drug_label(mock_client, "aspirin", "warfarin")
        assert result is None


# ---- _extract_relevant_text ----

class TestExtractRelevantText:
    def test_drug_found_in_text(self, service):
        text = "A" * 300 + "warfarin increases bleeding" + "B" * 300
        result = service._extract_relevant_text(text, "warfarin")
        assert "warfarin" in result.lower()

    def test_drug_not_found_truncates(self, service):
        text = "X" * 600
        result = service._extract_relevant_text(text, "warfarin", max_length=100)
        assert len(result) <= 104  # 100 + "..."

    def test_empty_text(self, service):
        assert service._extract_relevant_text("", "warfarin") == ""

    def test_short_text_returned_as_is(self, service):
        text = "warfarin is a drug"
        result = service._extract_relevant_text(text, "warfarin")
        assert result == text


# ---- _combine_interactions ----

class TestCombineInteractions:
    def test_empty_list(self, service):
        assert service._combine_interactions([]) == {}

    def test_single_interaction(self, service):
        interactions = [{"severity": "major", "description": "bleeding"}]
        result = service._combine_interactions(interactions)
        assert result["severity"] == "major"

    def test_picks_most_severe(self, service):
        interactions = [
            {"severity": "minor", "description": "mild effect"},
            {"severity": "major", "description": "bleeding"},
        ]
        result = service._combine_interactions(interactions)
        assert result["severity"] == "major"

    def test_combines_descriptions(self, service):
        interactions = [
            {"severity": "major", "description": "bleeding risk"},
            {"severity": "moderate", "description": "reduced efficacy"},
        ]
        result = service._combine_interactions(interactions)
        assert "bleeding risk" in result["description"]
