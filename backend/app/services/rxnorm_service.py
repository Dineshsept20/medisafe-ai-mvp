"""
RxNorm Service for MediSafe AI MVP.

Provides advanced drug name normalization, spelling correction,
and drug information lookup using the RxNorm API.
"""

import logging
from typing import Optional, Dict, Any, List

from app.config import settings
from app.services.shared.drug_data import (
    BRAND_TO_GENERIC,
    SPELLING_CORRECTIONS,
    correct_spelling,
    local_normalize,
)
from app.services.shared.http_client import create_api_client, safe_api_call

logger = logging.getLogger(__name__)


class RxNormService:
    """
    Service for drug name normalization and lookup using RxNorm API.
    
    RxNorm is a standardized nomenclature for clinical drugs maintained by NLM.
    API Documentation: https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html
    
    All APIs are free with no authentication required.
    """
    
    # Reference the shared data (kept as class attrs for backward compatibility)
    BRAND_TO_GENERIC = BRAND_TO_GENERIC
    SPELLING_CORRECTIONS = SPELLING_CORRECTIONS
    
    def __init__(self):
        self.timeout = settings.external_api_timeout
        self.base_url = "https://rxnav.nlm.nih.gov/REST"
    
    def _correct_spelling(self, drug_name: str) -> str:
        """Correct common misspellings."""
        return correct_spelling(drug_name)
    
    def _local_normalize(self, drug_name: str) -> Optional[Dict[str, Any]]:
        """
        Attempt local normalization using brand-to-generic mapping.
        Returns None if not found locally.
        """
        return local_normalize(drug_name)
    
    async def get_rxcui(self, drug_name: str) -> Optional[str]:
        """
        Get the RxNorm Concept Unique Identifier (RxCUI) for a drug.
        
        Args:
            drug_name: Drug name to look up
            
        Returns:
            RxCUI string or None if not found
        """
        async with create_api_client(timeout=self.timeout) as client:
            # Try exact match first
            response = await safe_api_call(
                client, "GET",
                f"{self.base_url}/rxcui.json",
                params={"name": drug_name, "search": 1},
                service_name="RxNorm",
                context=f"get_rxcui({drug_name})",
            )
            
            if response and response.status_code == 200:
                data = response.json()
                id_group = data.get("idGroup", {})
                rxnorm_id = id_group.get("rxnormId")
                
                if rxnorm_id:
                    return rxnorm_id[0] if isinstance(rxnorm_id, list) else rxnorm_id
            
            # Try approximate match
            response = await safe_api_call(
                client, "GET",
                f"{self.base_url}/approximateTerm.json",
                params={"term": drug_name, "maxEntries": 1},
                service_name="RxNorm",
                context=f"approximate_rxcui({drug_name})",
            )
            
            if response and response.status_code == 200:
                data = response.json()
                candidates = data.get("approximateGroup", {}).get("candidate", [])
                if candidates:
                    return candidates[0].get("rxcui")
        
        return None
    
    async def get_drug_info(self, rxcui: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed drug information from RxCUI.
        
        Args:
            rxcui: RxNorm Concept Unique Identifier
            
        Returns:
            Dict with drug name, type, and related info
        """
        async with create_api_client(timeout=self.timeout) as client:
            response = await safe_api_call(
                client, "GET",
                f"{self.base_url}/rxcui/{rxcui}/properties.json",
                service_name="RxNorm",
                context=f"drug_info({rxcui})",
            )
            
            if response and response.status_code == 200:
                data = response.json()
                props = data.get("properties", {})
                return {
                    "rxcui": rxcui,
                    "name": props.get("name"),
                    "synonym": props.get("synonym"),
                    "tty": props.get("tty"),
                }
        
        return None
    
    async def get_generic_name(self, rxcui: str) -> Optional[str]:
        """
        Get the generic (ingredient) name for a drug.
        
        Args:
            rxcui: RxNorm Concept Unique Identifier
            
        Returns:
            Generic drug name or None
        """
        async with create_api_client(timeout=self.timeout) as client:
            response = await safe_api_call(
                client, "GET",
                f"{self.base_url}/rxcui/{rxcui}/related.json",
                params={"tty": "IN"},
                service_name="RxNorm",
                context=f"generic_name({rxcui})",
            )
            
            if response and response.status_code == 200:
                data = response.json()
                related_group = data.get("relatedGroup", {})
                concept_groups = related_group.get("conceptGroup", [])
                
                for group in concept_groups:
                    concepts = group.get("conceptProperties", [])
                    if concepts:
                        return concepts[0].get("name", "").lower()
        
        return None
    
    async def get_spelling_suggestions(self, drug_name: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Get spelling suggestions for a potentially misspelled drug name.
        
        Args:
            drug_name: Potentially misspelled drug name
            max_results: Maximum number of suggestions to return
            
        Returns:
            List of suggestion dicts with name, rxcui, and score
        """
        suggestions = []
        
        async with create_api_client(timeout=self.timeout) as client:
            response = await safe_api_call(
                client, "GET",
                f"{self.base_url}/spellingsuggestions.json",
                params={"name": drug_name},
                service_name="RxNorm",
                context=f"spelling({drug_name})",
            )
            
            if response and response.status_code == 200:
                data = response.json()
                suggestion_group = data.get("suggestionGroup", {})
                suggestion_list = suggestion_group.get("suggestionList", {})
                names = suggestion_list.get("suggestion", [])
                
                for i, name in enumerate(names[:max_results]):
                    suggestions.append({
                        "name": name,
                        "rank": i + 1,
                        "source": "rxnorm_spelling"
                    })
        
        return suggestions
    
    async def get_approximate_matches(self, drug_name: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Get approximate matches for a drug name using RxNorm's fuzzy search.
        
        Args:
            drug_name: Drug name to search
            max_results: Maximum number of matches to return
            
        Returns:
            List of match dicts with name, rxcui, and score
        """
        matches = []
        
        async with create_api_client(timeout=self.timeout) as client:
            response = await safe_api_call(
                client, "GET",
                f"{self.base_url}/approximateTerm.json",
                params={"term": drug_name, "maxEntries": max_results},
                service_name="RxNorm",
                context=f"approximate({drug_name})",
            )
            
            if response and response.status_code == 200:
                data = response.json()
                candidates = data.get("approximateGroup", {}).get("candidate", [])
                
                for candidate in candidates:
                    matches.append({
                        "name": candidate.get("name"),
                        "rxcui": candidate.get("rxcui"),
                        "score": candidate.get("score"),
                        "rank": candidate.get("rank"),
                        "source": "rxnorm_approximate"
                    })
        
        return matches
    
    async def normalize(self, drug_name: str) -> Dict[str, Any]:
        """
        Normalize a drug name to its generic equivalent.
        
        This is the main method that combines all normalization strategies:
        1. Spelling correction
        2. Local brand-to-generic mapping
        3. RxNorm API lookup
        4. Fuzzy matching as fallback
        
        Args:
            drug_name: Drug name to normalize (brand or generic)
            
        Returns:
            Dict with normalization results including:
            - original: Original input
            - normalized: Normalized generic name
            - confidence: Confidence score (0-1)
            - found: Whether drug was found in any database
            - source: Where the normalization came from
            - suggestions: Spelling suggestions if applicable
        """
        original = drug_name.strip()
        
        if not original:
            return {
                "original": original,
                "normalized": original,
                "confidence": 0,
                "found": False,
                "source": "empty_input"
            }
        
        # Step 1: Try local normalization (fastest)
        local_result = self._local_normalize(original)
        if local_result:
            logger.debug(f"Local normalization: {original} -> {local_result['normalized']}")
            return local_result
        
        # Step 2: Try RxNorm API
        try:
            rxcui = await self.get_rxcui(original)
            
            if rxcui:
                generic = await self.get_generic_name(rxcui)
                
                if generic:
                    return {
                        "original": original,
                        "normalized": generic,
                        "confidence": 0.9,
                        "found": True,
                        "source": "rxnorm_api",
                        "rxcui": rxcui
                    }
                
                info = await self.get_drug_info(rxcui)
                if info and info.get("name"):
                    return {
                        "original": original,
                        "normalized": info["name"].lower(),
                        "confidence": 0.8,
                        "found": True,
                        "source": "rxnorm_api",
                        "rxcui": rxcui
                    }
            
            # Step 3: Try spelling suggestions
            suggestions = await self.get_spelling_suggestions(original)
            if suggestions:
                first_suggestion = suggestions[0]["name"]
                suggested_rxcui = await self.get_rxcui(first_suggestion)
                
                if suggested_rxcui:
                    generic = await self.get_generic_name(suggested_rxcui)
                    if generic:
                        return {
                            "original": original,
                            "normalized": generic,
                            "corrected_from": first_suggestion,
                            "confidence": 0.7,
                            "found": True,
                            "source": "rxnorm_spelling_suggestion",
                            "rxcui": suggested_rxcui,
                            "suggestions": [s["name"] for s in suggestions[:3]]
                        }
            
            # Step 4: Try approximate matching
            matches = await self.get_approximate_matches(original)
            if matches:
                best_match = matches[0]
                if best_match.get("rxcui"):
                    generic = await self.get_generic_name(best_match["rxcui"])
                    if generic:
                        return {
                            "original": original,
                            "normalized": generic,
                            "matched_to": best_match["name"],
                            "confidence": 0.6,
                            "found": True,
                            "source": "rxnorm_approximate",
                            "rxcui": best_match["rxcui"]
                        }
                        
        except Exception as e:
            logger.warning(f"RxNorm API error for {original}: {e}")
        
        # Fallback: Return original (lowercased) as normalized
        corrected = self._correct_spelling(original)
        return {
            "original": original,
            "normalized": corrected,
            "confidence": 0.5,
            "found": False,
            "source": "fallback"
        }
    
    async def search_drugs(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for drugs matching a query.
        
        Combines local database search with RxNorm API.
        
        Args:
            query: Search query
            limit: Maximum results to return
            
        Returns:
            List of matching drug dicts
        """
        results = []
        query_lower = query.lower()
        
        # Search local database first
        for brand, generic in self.BRAND_TO_GENERIC.items():
            if query_lower in brand or query_lower in generic:
                results.append({
                    "name": brand.title(),
                    "generic_name": generic,
                    "source": "local"
                })
        
        # Add RxNorm approximate matches
        try:
            matches = await self.get_approximate_matches(query, max_results=limit)
            for match in matches:
                name_lower = match["name"].lower() if match.get("name") else ""
                if not any(r.get("name", "").lower() == name_lower for r in results):
                    results.append({
                        "name": match["name"],
                        "rxcui": match.get("rxcui"),
                        "source": "rxnorm"
                    })
        except Exception as e:
            logger.debug(f"RxNorm search error: {e}")
        
        return results[:limit]


# Singleton instance
rxnorm_service = RxNormService()
