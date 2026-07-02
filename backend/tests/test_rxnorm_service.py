"""
Tests for RxNorm normalization service.

Covers: spelling correction, local normalization, RxNorm API calls,
spelling suggestions, approximate matches, drug search, and the
main normalize() orchestrator.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from app.services.rxnorm_service import RxNormService


@pytest.fixture
def service():
    return RxNormService()


# ---- _correct_spelling ----

class TestCorrectSpelling:
    def test_known_misspelling(self, service):
        assert service._correct_spelling("advile") == "advil"

    def test_no_correction_needed(self, service):
        assert service._correct_spelling("lisinopril") == "lisinopril"

    def test_uppercase_input(self, service):
        assert service._correct_spelling("ADVILE") == "advil"

    def test_whitespace_stripped(self, service):
        assert service._correct_spelling("  advile  ") == "advil"


# ---- _local_normalize ----

class TestLocalNormalize:
    def test_brand_to_generic(self, service):
        result = service._local_normalize("Advil")
        assert result is not None
        assert result["normalized"] == "ibuprofen"
        assert result["is_brand_name"] is True
        assert result["confidence"] == 1.0

    def test_generic_passthrough(self, service):
        result = service._local_normalize("ibuprofen")
        assert result is not None
        assert result["normalized"] == "ibuprofen"
        assert result["is_brand_name"] is False

    def test_misspelled_brand(self, service):
        result = service._local_normalize("advile")
        assert result is not None
        assert result["normalized"] == "ibuprofen"
        assert result["corrected_from"] == "advile"
        assert result["confidence"] == 0.9

    def test_unknown_drug(self, service):
        assert service._local_normalize("unknowndrug123") is None


# ---- get_rxcui ----

class TestGetRxcui:
    @pytest.mark.asyncio
    async def test_exact_match(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "idGroup": {"rxnormId": ["12345"]}
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            rxcui = await service.get_rxcui("ibuprofen")
        assert rxcui == "12345"

    @pytest.mark.asyncio
    async def test_exact_match_string_id(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "idGroup": {"rxnormId": "99999"}
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            rxcui = await service.get_rxcui("ibuprofen")
        assert rxcui == "99999"

    @pytest.mark.asyncio
    async def test_no_exact_match_falls_back_to_approximate(self, service):
        no_id_resp = MagicMock()
        no_id_resp.status_code = 200
        no_id_resp.json.return_value = {"idGroup": {}}

        approx_resp = MagicMock()
        approx_resp.status_code = 200
        approx_resp.json.return_value = {
            "approximateGroup": {
                "candidate": [{"rxcui": "77777"}]
            }
        }

        mock_client = AsyncMock()
        mock_client.get.side_effect = [no_id_resp, approx_resp]
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            rxcui = await service.get_rxcui("unknowndrug")
        assert rxcui == "77777"

    @pytest.mark.asyncio
    async def test_no_match_at_all(self, service):
        no_id_resp = MagicMock()
        no_id_resp.status_code = 200
        no_id_resp.json.return_value = {"idGroup": {}}

        no_approx_resp = MagicMock()
        no_approx_resp.status_code = 200
        no_approx_resp.json.return_value = {
            "approximateGroup": {"candidate": []}
        }

        mock_client = AsyncMock()
        mock_client.get.side_effect = [no_id_resp, no_approx_resp]
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            rxcui = await service.get_rxcui("unknowndrug")
        assert rxcui is None

    @pytest.mark.asyncio
    async def test_api_exception(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.ConnectError("fail")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            rxcui = await service.get_rxcui("ibuprofen")
        assert rxcui is None


# ---- get_drug_info ----

class TestGetDrugInfo:
    @pytest.mark.asyncio
    async def test_success(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "properties": {
                "name": "Ibuprofen",
                "synonym": "Advil",
                "tty": "IN",
            }
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            info = await service.get_drug_info("12345")
        assert info["name"] == "Ibuprofen"
        assert info["rxcui"] == "12345"

    @pytest.mark.asyncio
    async def test_api_error(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.ConnectError("fail")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            info = await service.get_drug_info("12345")
        assert info is None

    @pytest.mark.asyncio
    async def test_non_200_status(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 404

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            info = await service.get_drug_info("99999")
        assert info is None


# ---- get_generic_name ----

class TestGetGenericName:
    @pytest.mark.asyncio
    async def test_found(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "relatedGroup": {
                "conceptGroup": [
                    {"conceptProperties": [{"name": "Ibuprofen"}]}
                ]
            }
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            name = await service.get_generic_name("12345")
        assert name == "ibuprofen"

    @pytest.mark.asyncio
    async def test_empty_concept_groups(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "relatedGroup": {"conceptGroup": []}
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            name = await service.get_generic_name("12345")
        assert name is None

    @pytest.mark.asyncio
    async def test_api_error(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.ConnectError("fail")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            name = await service.get_generic_name("12345")
        assert name is None


# ---- get_spelling_suggestions ----

class TestGetSpellingSuggestions:
    @pytest.mark.asyncio
    async def test_returns_suggestions(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "suggestionGroup": {
                "suggestionList": {
                    "suggestion": ["ibuprofen", "ibuprophen"]
                }
            }
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            suggestions = await service.get_spelling_suggestions("ibuprofin")
        assert len(suggestions) == 2
        assert suggestions[0]["name"] == "ibuprofen"
        assert suggestions[0]["rank"] == 1

    @pytest.mark.asyncio
    async def test_respects_max_results(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "suggestionGroup": {
                "suggestionList": {
                    "suggestion": ["a", "b", "c", "d", "e"]
                }
            }
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            suggestions = await service.get_spelling_suggestions("x", max_results=2)
        assert len(suggestions) == 2

    @pytest.mark.asyncio
    async def test_api_error_returns_empty(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.ConnectError("fail")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            suggestions = await service.get_spelling_suggestions("x")
        assert suggestions == []


# ---- get_approximate_matches ----

class TestGetApproximateMatches:
    @pytest.mark.asyncio
    async def test_returns_matches(self, service):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "approximateGroup": {
                "candidate": [
                    {"name": "Ibuprofen", "rxcui": "5640", "score": "100", "rank": "1"}
                ]
            }
        }

        mock_client = AsyncMock()
        mock_client.get.return_value = mock_resp
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            matches = await service.get_approximate_matches("ibuprof")
        assert len(matches) == 1
        assert matches[0]["rxcui"] == "5640"

    @pytest.mark.asyncio
    async def test_api_error_returns_empty(self, service):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.ConnectError("fail")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("httpx.AsyncClient", return_value=mock_client):
            matches = await service.get_approximate_matches("x")
        assert matches == []


# ---- normalize (main orchestrator) ----

class TestNormalize:
    @pytest.mark.asyncio
    async def test_empty_input(self, service):
        result = await service.normalize("")
        assert result["found"] is False
        assert result["source"] == "empty_input"

    @pytest.mark.asyncio
    async def test_local_mapping_used(self, service):
        result = await service.normalize("Advil")
        assert result["normalized"] == "ibuprofen"
        assert result["source"] == "local_mapping"

    @pytest.mark.asyncio
    async def test_rxnorm_api_generic(self, service):
        with patch.object(service, "_local_normalize", return_value=None), \
             patch.object(service, "get_rxcui", return_value="12345"), \
             patch.object(service, "get_generic_name", return_value="ibuprofen"):
            result = await service.normalize("SomeBrandDrug")
        assert result["normalized"] == "ibuprofen"
        assert result["source"] == "rxnorm_api"

    @pytest.mark.asyncio
    async def test_rxnorm_api_drug_info_fallback(self, service):
        with patch.object(service, "_local_normalize", return_value=None), \
             patch.object(service, "get_rxcui", return_value="12345"), \
             patch.object(service, "get_generic_name", return_value=None), \
             patch.object(service, "get_drug_info", return_value={"name": "SomeDrug"}):
            result = await service.normalize("SomeBrandDrug")
        assert result["normalized"] == "somedrug"
        assert result["source"] == "rxnorm_api"

    @pytest.mark.asyncio
    async def test_spelling_suggestion_path(self, service):
        with patch.object(service, "_local_normalize", return_value=None), \
             patch.object(service, "get_rxcui", side_effect=[None, "55555"]), \
             patch.object(service, "get_spelling_suggestions", return_value=[
                 {"name": "ibuprofen", "rank": 1, "source": "rxnorm_spelling"}
             ]), \
             patch.object(service, "get_generic_name", return_value="ibuprofen"):
            result = await service.normalize("ibuprofin")
        assert result["normalized"] == "ibuprofen"
        assert result["source"] == "rxnorm_spelling_suggestion"

    @pytest.mark.asyncio
    async def test_approximate_match_path(self, service):
        with patch.object(service, "_local_normalize", return_value=None), \
             patch.object(service, "get_rxcui", return_value=None), \
             patch.object(service, "get_spelling_suggestions", return_value=[]), \
             patch.object(service, "get_approximate_matches", return_value=[
                 {"name": "Ibuprofen", "rxcui": "5640", "score": "100", "rank": "1"}
             ]), \
             patch.object(service, "get_generic_name", return_value="ibuprofen"):
            result = await service.normalize("ibupr")
        assert result["normalized"] == "ibuprofen"
        assert result["source"] == "rxnorm_approximate"

    @pytest.mark.asyncio
    async def test_complete_fallback(self, service):
        with patch.object(service, "_local_normalize", return_value=None), \
             patch.object(service, "get_rxcui", return_value=None), \
             patch.object(service, "get_spelling_suggestions", return_value=[]), \
             patch.object(service, "get_approximate_matches", return_value=[]):
            result = await service.normalize("totallyfakedrug")
        assert result["found"] is False
        assert result["source"] == "fallback"

    @pytest.mark.asyncio
    async def test_api_exception_falls_back(self, service):
        with patch.object(service, "_local_normalize", return_value=None), \
             patch.object(service, "get_rxcui", side_effect=Exception("network error")):
            result = await service.normalize("anydrug")
        assert result["found"] is False
        assert result["source"] == "fallback"


# ---- search_drugs ----

class TestSearchDrugs:
    @pytest.mark.asyncio
    async def test_local_matches(self, service):
        with patch.object(service, "get_approximate_matches", return_value=[]):
            results = await service.search_drugs("advil")
        names = [r["name"].lower() for r in results]
        assert "advil" in names

    @pytest.mark.asyncio
    async def test_includes_rxnorm_results(self, service):
        with patch.object(service, "get_approximate_matches", return_value=[
            {"name": "CloudDrug", "rxcui": "99999"}
        ]):
            results = await service.search_drugs("cloud", limit=5)
        names = [r["name"] for r in results]
        assert "CloudDrug" in names

    @pytest.mark.asyncio
    async def test_deduplication(self, service):
        with patch.object(service, "get_approximate_matches", return_value=[
            {"name": "Advil", "rxcui": "5640"}
        ]):
            results = await service.search_drugs("advil", limit=20)
        advil_count = sum(1 for r in results if r["name"].lower() == "advil")
        assert advil_count == 1

    @pytest.mark.asyncio
    async def test_limit_respected(self, service):
        with patch.object(service, "get_approximate_matches", return_value=[]):
            results = await service.search_drugs("a", limit=3)
        assert len(results) <= 3

    @pytest.mark.asyncio
    async def test_rxnorm_error_still_returns_local(self, service):
        with patch.object(service, "get_approximate_matches", side_effect=Exception("fail")):
            results = await service.search_drugs("advil")
        names = [r["name"].lower() for r in results]
        assert "advil" in names
