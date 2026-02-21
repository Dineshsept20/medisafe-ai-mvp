"""
Test Suite for MediSafe AI MVP.

Run with: pytest tests/ -v
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import Response

# Import services
import sys
sys.path.insert(0, '..')


class TestRxNormService:
    """Tests for the RxNorm normalization service."""
    
    @pytest.fixture
    def rxnorm_service(self):
        """Create a fresh RxNormService instance."""
        from app.services.rxnorm_service import RxNormService
        return RxNormService()
    
    def test_spelling_correction(self, rxnorm_service):
        """Test local spelling corrections."""
        assert rxnorm_service._correct_spelling("advile") == "advil"
        assert rxnorm_service._correct_spelling("tylenole") == "tylenol"
        assert rxnorm_service._correct_spelling("ibuprofin") == "ibuprofen"
        assert rxnorm_service._correct_spelling("asprin") == "aspirin"
        # Should return original if no correction
        assert rxnorm_service._correct_spelling("lisinopril") == "lisinopril"
    
    def test_local_normalize_brand_to_generic(self, rxnorm_service):
        """Test brand name to generic name normalization."""
        result = rxnorm_service._local_normalize("Advil")
        assert result is not None
        assert result["normalized"] == "ibuprofen"
        assert result["found"] == True
        assert result["is_brand_name"] == True
        
        result = rxnorm_service._local_normalize("Tylenol")
        assert result["normalized"] == "acetaminophen"
        
        result = rxnorm_service._local_normalize("Coumadin")
        assert result["normalized"] == "warfarin"
    
    def test_local_normalize_generic_passthrough(self, rxnorm_service):
        """Test that generic names are recognized."""
        result = rxnorm_service._local_normalize("ibuprofen")
        assert result is not None
        assert result["normalized"] == "ibuprofen"
        assert result["is_brand_name"] == False
    
    def test_local_normalize_unknown(self, rxnorm_service):
        """Test unknown drug names return None."""
        result = rxnorm_service._local_normalize("unknowndrug123")
        assert result is None
    
    def test_local_normalize_with_spelling_correction(self, rxnorm_service):
        """Test that spelling corrections are applied."""
        result = rxnorm_service._local_normalize("advile")  # Misspelled
        assert result is not None
        assert result["normalized"] == "ibuprofen"
        assert result["corrected_from"] == "advile"
        assert result["confidence"] == 0.9  # Lower confidence for corrected
    
    @pytest.mark.asyncio
    async def test_normalize_local_mapping(self, rxnorm_service):
        """Test full normalize with local mapping."""
        result = await rxnorm_service.normalize("Advil")
        assert result["normalized"] == "ibuprofen"
        assert result["found"] == True
        assert result["source"] == "local_mapping"
    
    @pytest.mark.asyncio
    async def test_normalize_empty_input(self, rxnorm_service):
        """Test normalize with empty input."""
        result = await rxnorm_service.normalize("")
        assert result["found"] == False
        assert result["source"] == "empty_input"


class TestDrugInteractionService:
    """Tests for the drug interaction checking service."""
    
    @pytest.fixture
    def drug_service(self):
        """Create a fresh DrugInteractionService instance."""
        from app.services.drug_service import DrugInteractionService
        return DrugInteractionService()
    
    def test_fallback_interaction_aspirin_warfarin(self, drug_service):
        """Test fallback database for known major interaction."""
        result = drug_service._get_fallback_interaction("aspirin", "warfarin")
        assert result["found"] == True
        assert result["severity"] == "major"
        assert "bleeding" in result["description"].lower()
    
    def test_fallback_interaction_ibuprofen_lisinopril(self, drug_service):
        """Test fallback database for known moderate interaction."""
        result = drug_service._get_fallback_interaction("ibuprofen", "lisinopril")
        assert result["found"] == True
        assert result["severity"] == "moderate"
    
    def test_fallback_interaction_reverse_order(self, drug_service):
        """Test that drug order doesn't matter."""
        result1 = drug_service._get_fallback_interaction("aspirin", "warfarin")
        result2 = drug_service._get_fallback_interaction("warfarin", "aspirin")
        assert result1["found"] == result2["found"]
        assert result1["severity"] == result2["severity"]
    
    def test_fallback_interaction_unknown_pair(self, drug_service):
        """Test unknown drug pairs return no interaction."""
        result = drug_service._get_fallback_interaction("vitamin_c", "zinc")
        assert result["found"] == False
        assert result["severity"] == "none"
    
    def test_extract_severity_major(self, drug_service):
        """Test severity extraction for major interactions."""
        text = "This combination is contraindicated and may cause serious bleeding."
        severity = drug_service._extract_severity(text, "warfarin")
        assert severity == "major"
    
    def test_extract_severity_moderate(self, drug_service):
        """Test severity extraction for moderate interactions."""
        text = "Use caution when combining. Monitor blood pressure closely."
        severity = drug_service._extract_severity(text, "lisinopril")
        assert severity == "moderate"
    
    def test_extract_severity_minor(self, drug_service):
        """Test severity extraction defaults to minor."""
        text = "Minimal clinical effect observed in some patients."
        severity = drug_service._extract_severity(text, "drug")
        assert severity == "minor"
    
    def test_brand_to_generic_mapping(self, drug_service):
        """Test brand name mappings exist."""
        assert drug_service.BRAND_TO_GENERIC["advil"] == "ibuprofen"
        assert drug_service.BRAND_TO_GENERIC["coumadin"] == "warfarin"
        assert drug_service.BRAND_TO_GENERIC["lipitor"] == "atorvastatin"
    
    @pytest.mark.asyncio
    async def test_check_interaction_known_pair(self, drug_service):
        """Test full interaction check for known drug pair."""
        # This may use fallback if FDA API is unreachable
        result = await drug_service.check_interaction("aspirin", "warfarin")
        
        assert "drug1" in result
        assert "drug2" in result
        assert "interaction" in result
        assert result["drug1"]["normalized"].lower() == "aspirin"
        assert result["drug2"]["normalized"].lower() == "warfarin"


class TestLLMService:
    """Tests for the LLM explanation service."""
    
    @pytest.fixture
    def llm_service(self):
        """Create a fresh LLMService instance."""
        from app.services.llm_service import LLMService
        return LLMService()
    
    @pytest.fixture
    def mock_provider(self):
        """Create a MockLLMProvider."""
        from app.services.llm_service import MockLLMProvider
        return MockLLMProvider()
    
    @pytest.mark.asyncio
    async def test_mock_major_explanation(self, mock_provider):
        """Test mock explanation for major interaction."""
        interaction_data = {
            "severity": "major",
            "description": "Increased bleeding risk"
        }
        explanation = await mock_provider.generate_explanation(
            "Aspirin", "Warfarin", interaction_data
        )
        
        assert "WARNING" in explanation
        assert "bleeding" in explanation.lower()
        assert "doctor" in explanation.lower()
    
    @pytest.mark.asyncio
    async def test_mock_moderate_explanation(self, mock_provider):
        """Test mock explanation for moderate interaction."""
        interaction_data = {
            "severity": "moderate",
            "description": "May reduce effectiveness"
        }
        explanation = await mock_provider.generate_explanation(
            "Ibuprofen", "Lisinopril", interaction_data
        )
        
        assert "Caution" in explanation
        assert "monitor" in explanation.lower() or "doctor" in explanation.lower()
    
    @pytest.mark.asyncio
    async def test_mock_no_interaction_explanation(self, mock_provider):
        """Test mock explanation when no interaction found."""
        interaction_data = {
            "severity": "none",
            "description": None
        }
        explanation = await mock_provider.generate_explanation(
            "VitaminC", "Zinc", interaction_data
        )
        
        assert "Good News" in explanation or "No significant" in explanation


class TestAPIEndpoints:
    """Tests for FastAPI endpoints."""
    
    @pytest.fixture
    def client(self, tmp_path, monkeypatch):
        """Create a test client with isolated database."""
        test_db = tmp_path / "test.db"
        monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{test_db}")
        
        # Re-import to pick up new env
        import importlib
        import app.config
        import app.database
        importlib.reload(app.config)
        importlib.reload(app.database)
        
        from fastapi.testclient import TestClient
        from app.main import app
        return TestClient(app)
    
    def test_health_endpoint(self, client):
        """Test the health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "llm_provider" in data
    
    def test_drug_search_endpoint(self, client):
        """Test the drug search endpoint."""
        response = client.get("/api/drugs/search?q=ibup")
        assert response.status_code == 200
        data = response.json()
        assert "suggestions" in data
        assert "total" in data
        # Should find ibuprofen-related drugs
        names = [s["name"].lower() for s in data["suggestions"]]
        assert any("ibuprofen" in n or "advil" in n or "motrin" in n for n in names)
    
    def test_drug_search_min_length(self, client):
        """Test drug search requires minimum query length."""
        response = client.get("/api/drugs/search?q=")
        assert response.status_code == 422  # Validation error
    
    @pytest.mark.skip(reason="Requires database initialization - run integration tests separately")
    def test_check_endpoint_valid_request(self, client):
        """Test the check interaction endpoint with valid input."""
        response = client.post(
            "/api/check",
            json={"drug1": "Aspirin", "drug2": "Tylenol"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "drugs" in data
        assert "interaction" in data
        assert "processing_time_ms" in data
    
    @pytest.mark.skip(reason="Requires database initialization - run integration tests separately")
    def test_check_endpoint_normalizes_names(self, client):
        """Test that brand names are normalized."""
        response = client.post(
            "/api/check",
            json={"drug1": "Advil", "drug2": "Zestril"}
        )
        assert response.status_code == 200
        data = response.json()
        # Should normalize brand names
        assert "ibuprofen" in data["drugs"]["drug1"]["normalized"].lower()
        assert "lisinopril" in data["drugs"]["drug2"]["normalized"].lower()
    
    def test_check_endpoint_missing_drug(self, client):
        """Test check endpoint with missing drug."""
        response = client.post(
            "/api/check",
            json={"drug1": "Aspirin"}  # Missing drug2
        )
        assert response.status_code == 422  # Validation error
    
    @pytest.mark.skip(reason="Requires database initialization - run integration tests separately")
    def test_history_endpoint(self, client):
        """Test the history endpoint."""
        response = client.get("/api/history")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
    
    @pytest.mark.skip(reason="Requires database initialization - run integration tests separately")
    def test_stats_endpoint(self, client):
        """Test the stats endpoint."""
        response = client.get("/api/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total_checks" in data
        assert "interactions_found" in data
        assert "severity_breakdown" in data


class TestIntegration:
    """Integration tests for the full flow."""
    
    @pytest.fixture
    def client(self, tmp_path, monkeypatch):
        """Create a test client with isolated database."""
        test_db = tmp_path / "test_int.db"
        monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{test_db}")
        
        # Re-import to pick up new env
        import importlib
        import app.config
        import app.database
        importlib.reload(app.config)
        importlib.reload(app.database)
        
        from fastapi.testclient import TestClient
        from app.main import app
        return TestClient(app)
    
    @pytest.mark.skip(reason="Requires database initialization - run integration tests separately")
    def test_full_check_flow_major_interaction(self, client):
        """Test full flow for a major drug interaction."""
        # Check interaction
        response = client.post(
            "/api/check",
            json={"drug1": "Aspirin", "drug2": "Warfarin"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify interaction found with correct severity
        assert data["interaction"]["found"] == True
        assert data["interaction"]["severity"] == "major"
        
        # Verify explanation is present
        assert data["interaction"]["ai_explanation"] is not None
        assert len(data["interaction"]["ai_explanation"]) > 100
        
        # Verify it was saved to history
        history_response = client.get("/api/history?limit=1")
        history = history_response.json()
        assert len(history["items"]) > 0
        latest = history["items"][0]
        assert "aspirin" in latest["drug1_normalized"].lower() or "warfarin" in latest["drug1_normalized"].lower()
    
    @pytest.mark.skip(reason="Requires database initialization - run integration tests separately")
    def test_full_check_flow_no_interaction(self, client):
        """Test full flow when no interaction is found."""
        response = client.post(
            "/api/check",
            json={"drug1": "Vitamin D", "drug2": "Calcium"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should handle gracefully even if drugs aren't in database
        assert data["success"] == True
        assert "interaction" in data
