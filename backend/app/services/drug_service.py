"""
Drug Interaction Service for MediSafe AI MVP.

Integrates with OpenFDA API for drug interaction data
and RxNorm API for drug name normalization.
"""

import logging
from typing import Optional, Dict, Any, List
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class DrugInteractionService:
    """
    Service for checking drug interactions using FDA and RxNorm APIs.
    
    External APIs used (all free, no auth required):
    - OpenFDA: https://api.fda.gov/drug/label.json
    - RxNorm: https://rxnav.nlm.nih.gov/REST/
    """
    
    # Common brand name to generic name mappings (fallback)
    BRAND_TO_GENERIC = {
        "advil": "ibuprofen",
        "motrin": "ibuprofen",
        "tylenol": "acetaminophen",
        "aspirin": "aspirin",
        "bayer": "aspirin",
        "zestril": "lisinopril",
        "prinivil": "lisinopril",
        "coumadin": "warfarin",
        "jantoven": "warfarin",
        "lipitor": "atorvastatin",
        "prilosec": "omeprazole",
        "nexium": "esomeprazole",
        "norvasc": "amlodipine",
        "glucophage": "metformin",
        "zocor": "simvastatin",
        "crestor": "rosuvastatin",
        "plavix": "clopidogrel",
        "synthroid": "levothyroxine",
        "lasix": "furosemide",
        "xanax": "alprazolam",
        "valium": "diazepam",
        "ambien": "zolpidem",
        "viagra": "sildenafil",
        "cialis": "tadalafil",
        "prozac": "fluoxetine",
        "zoloft": "sertraline",
        "lexapro": "escitalopram",
    }
    
    def __init__(self):
        self.timeout = settings.external_api_timeout
        self.fda_base_url = "https://api.fda.gov/drug"
        self.rxnorm_base_url = "https://rxnav.nlm.nih.gov/REST"
    
    async def normalize_drug_name(self, drug_name: str) -> Dict[str, Any]:
        """
        Normalize a drug name using RxNorm API.
        
        Converts brand names to generic names.
        Example: "Advil" -> "ibuprofen"
        
        Args:
            drug_name: The drug name to normalize (brand or generic)
            
        Returns:
            Dict with normalized name, original, confidence, and found status
        """
        original = drug_name.strip()
        drug_lower = original.lower()
        
        # First check local mapping (faster)
        if drug_lower in self.BRAND_TO_GENERIC:
            return {
                "original": original,
                "normalized": self.BRAND_TO_GENERIC[drug_lower],
                "confidence": 1.0,
                "found": True,
                "source": "local_mapping"
            }
        
        # Try RxNorm API
        api_error = None
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # First, get RxCUI for the drug name
                response = await client.get(
                    f"{self.rxnorm_base_url}/rxcui.json",
                    params={"name": drug_name, "search": 1}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Check if we got results
                    id_group = data.get("idGroup", {})
                    rxnorm_id = id_group.get("rxnormId")
                    
                    if rxnorm_id:
                        # Get the normalized name using the RxCUI
                        rxcui = rxnorm_id[0] if isinstance(rxnorm_id, list) else rxnorm_id
                        
                        # Get related generic names
                        related_response = await client.get(
                            f"{self.rxnorm_base_url}/rxcui/{rxcui}/related.json",
                            params={"tty": "IN"}  # IN = Ingredient (generic)
                        )
                        
                        if related_response.status_code == 200:
                            related_data = related_response.json()
                            related_group = related_data.get("relatedGroup", {})
                            concept_groups = related_group.get("conceptGroup", [])
                            
                            for group in concept_groups:
                                concepts = group.get("conceptProperties", [])
                                if concepts:
                                    normalized_name = concepts[0].get("name", "").lower()
                                    return {
                                        "original": original,
                                        "normalized": normalized_name,
                                        "confidence": 0.9,
                                        "found": True,
                                        "source": "rxnorm",
                                        "rxcui": rxcui
                                    }
                        
                        # If no related generic found, use the original RxNorm name
                        name = id_group.get("name", drug_name)
                        return {
                            "original": original,
                            "normalized": name.lower(),
                            "confidence": 0.8,
                            "found": True,
                            "source": "rxnorm",
                            "rxcui": rxcui
                        }
                
                logger.warning(f"Drug not found in RxNorm: {drug_name}")
                
        except httpx.TimeoutException:
            logger.warning(f"RxNorm API timeout for drug: {drug_name}")
            api_error = "RxNorm API timed out"
        except Exception as e:
            logger.warning(f"RxNorm API error for drug {drug_name}: {e}")
            api_error = f"RxNorm API error: {e}"
        
        # Fallback: return original name (lowercase)
        return {
            "original": original,
            "normalized": drug_lower,
            "confidence": 0.5,
            "found": False,
            "source": "fallback",
            "api_error": api_error,
        }
    
    async def check_fda_interaction(
        self, 
        drug1: str, 
        drug2: str
    ) -> Dict[str, Any]:
        """
        Check for drug interactions using OpenFDA API.
        
        Searches FDA drug labels for interaction information.
        
        Args:
            drug1: First drug name (should be normalized/generic)
            drug2: Second drug name (should be normalized/generic)
            
        Returns:
            Dict with interaction found, severity, description, and source
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Search for drug1's label and look for drug2 in interactions
                interactions_found = []
                
                # Search drug1's label for mentions of drug2
                result1 = await self._search_drug_label(client, drug1, drug2)
                if result1:
                    interactions_found.append(result1)
                
                # Search drug2's label for mentions of drug1
                result2 = await self._search_drug_label(client, drug2, drug1)
                if result2:
                    interactions_found.append(result2)
                
                if interactions_found:
                    # Combine and deduplicate findings
                    combined = self._combine_interactions(interactions_found)
                    return {
                        "found": True,
                        "severity": combined.get("severity", "unknown"),
                        "description": combined.get("description", ""),
                        "source": "OpenFDA",
                        "drug1": drug1,
                        "drug2": drug2
                    }
                
                # No interaction found in FDA database
                return {
                    "found": False,
                    "severity": "none",
                    "description": None,
                    "source": "OpenFDA",
                    "drug1": drug1,
                    "drug2": drug2
                }
                
        except httpx.TimeoutException:
            logger.warning(f"FDA API timeout for drugs: {drug1}, {drug2}")
            result = self._get_fallback_interaction(drug1, drug2)
            result["api_error"] = "FDA API timed out; using fallback data"
            return result
        except Exception as e:
            logger.warning(f"FDA API error for {drug1} + {drug2}: {e}")
            result = self._get_fallback_interaction(drug1, drug2)
            result["api_error"] = f"FDA API error: {e}; using fallback data"
            return result
    
    async def _search_drug_label(
        self, 
        client: httpx.AsyncClient, 
        primary_drug: str, 
        search_drug: str
    ) -> Optional[Dict[str, Any]]:
        """
        Search a drug's FDA label for mentions of another drug.
        """
        try:
            # Search FDA drug labels for the primary drug
            # and look in drug_interactions field for the search drug
            search_query = f'openfda.generic_name:"{primary_drug}" AND drug_interactions:"{search_drug}"'
            
            response = await client.get(
                f"{self.fda_base_url}/label.json",
                params={
                    "search": search_query,
                    "limit": 1
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                
                if results:
                    label = results[0]
                    interactions_text = label.get("drug_interactions", [""])[0]
                    
                    if interactions_text and search_drug.lower() in interactions_text.lower():
                        severity = self._extract_severity(interactions_text, search_drug)
                        return {
                            "description": self._extract_relevant_text(interactions_text, search_drug),
                            "severity": severity,
                            "source_drug": primary_drug
                        }
            
            # Try alternative search with brand name field
            alt_query = f'openfda.brand_name:"{primary_drug}" AND drug_interactions:"{search_drug}"'
            
            response = await client.get(
                f"{self.fda_base_url}/label.json",
                params={
                    "search": alt_query,
                    "limit": 1
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                
                if results:
                    label = results[0]
                    interactions_text = label.get("drug_interactions", [""])[0]
                    
                    if interactions_text and search_drug.lower() in interactions_text.lower():
                        severity = self._extract_severity(interactions_text, search_drug)
                        return {
                            "description": self._extract_relevant_text(interactions_text, search_drug),
                            "severity": severity,
                            "source_drug": primary_drug
                        }
                        
        except Exception as e:
            logger.warning(f"FDA label search failed for {primary_drug}/{search_drug}: {e}")
        
        return None
    
    def _extract_severity(self, text: str, drug_name: str) -> str:
        """
        Extract severity level from interaction text.
        """
        text_lower = text.lower()
        
        # Keywords indicating major severity
        major_keywords = [
            "contraindicated", "do not use", "avoid", "serious", 
            "life-threatening", "fatal", "death", "bleeding risk",
            "significant", "dangerous"
        ]
        
        # Keywords indicating moderate severity
        moderate_keywords = [
            "caution", "monitor", "may increase", "may decrease",
            "reduce", "careful", "adjust dose", "clinical significance"
        ]
        
        # Check for major severity indicators
        for keyword in major_keywords:
            if keyword in text_lower:
                return "major"
        
        # Check for moderate severity indicators
        for keyword in moderate_keywords:
            if keyword in text_lower:
                return "moderate"
        
        return "minor"
    
    def _extract_relevant_text(self, full_text: str, drug_name: str, max_length: int = 500) -> str:
        """
        Extract the most relevant portion of interaction text mentioning the drug.
        """
        if not full_text:
            return ""
        
        drug_lower = drug_name.lower()
        text_lower = full_text.lower()
        
        # Find the position of the drug mention
        pos = text_lower.find(drug_lower)
        
        if pos == -1:
            # Drug not found, return beginning of text
            return full_text[:max_length] + "..." if len(full_text) > max_length else full_text
        
        # Extract context around the drug mention
        start = max(0, pos - 200)
        end = min(len(full_text), pos + 300)
        
        extracted = full_text[start:end]
        
        # Clean up - try to start/end at sentence boundaries
        if start > 0:
            first_period = extracted.find(". ")
            if first_period > 0 and first_period < 50:
                extracted = extracted[first_period + 2:]
        
        if end < len(full_text):
            last_period = extracted.rfind(". ")
            if last_period > len(extracted) - 100:
                extracted = extracted[:last_period + 1]
        
        return extracted.strip()
    
    def _combine_interactions(self, interactions: List[Dict]) -> Dict[str, Any]:
        """
        Combine multiple interaction findings into one result.
        """
        if not interactions:
            return {}
        
        # Use the most severe finding
        severity_order = {"major": 3, "moderate": 2, "minor": 1, "unknown": 0}
        
        interactions.sort(
            key=lambda x: severity_order.get(x.get("severity", "unknown"), 0),
            reverse=True
        )
        
        best = interactions[0]
        
        # Combine descriptions if multiple sources
        if len(interactions) > 1:
            descriptions = [i.get("description", "") for i in interactions if i.get("description")]
            best["description"] = " | ".join(set(descriptions))[:1000]
        
        return best
    
    def _get_fallback_interaction(self, drug1: str, drug2: str) -> Dict[str, Any]:
        """
        Fallback interaction data for common drug pairs when API fails.
        """
        # Known interactions database (fallback)
        known_interactions = {
            ("ibuprofen", "lisinopril"): {
                "found": True,
                "severity": "moderate",
                "description": "NSAIDs such as ibuprofen may reduce the antihypertensive effect of ACE inhibitors like lisinopril. NSAIDs may also increase the risk of renal impairment, especially in patients with pre-existing renal dysfunction.",
            },
            ("ibuprofen", "aspirin"): {
                "found": True,
                "severity": "moderate",
                "description": "Concurrent use of ibuprofen and aspirin may reduce the cardioprotective effects of low-dose aspirin. If both are needed, take aspirin at least 30 minutes before ibuprofen.",
            },
            ("aspirin", "warfarin"): {
                "found": True,
                "severity": "major",
                "description": "Concurrent use of aspirin and warfarin significantly increases the risk of bleeding. This combination should be avoided unless specifically prescribed and monitored by a healthcare provider.",
            },
            ("warfarin", "ibuprofen"): {
                "found": True,
                "severity": "major",
                "description": "NSAIDs like ibuprofen can increase the anticoagulant effect of warfarin and increase the risk of bleeding. Monitor INR closely if concurrent use is necessary.",
            },
            ("metformin", "alcohol"): {
                "found": True,
                "severity": "moderate",
                "description": "Alcohol can potentiate the effect of metformin on lactate metabolism, increasing the risk of lactic acidosis. Limit alcohol consumption while taking metformin.",
            },
            ("simvastatin", "grapefruit"): {
                "found": True,
                "severity": "moderate",
                "description": "Grapefruit juice can significantly increase simvastatin levels, increasing the risk of muscle damage (myopathy). Avoid grapefruit while taking simvastatin.",
            },
            ("lisinopril", "potassium"): {
                "found": True,
                "severity": "moderate",
                "description": "ACE inhibitors like lisinopril can increase potassium levels. Use potassium supplements with caution and monitor serum potassium.",
            },
        }
        
        # Check both orderings
        key1 = (drug1.lower(), drug2.lower())
        key2 = (drug2.lower(), drug1.lower())
        
        if key1 in known_interactions:
            result = known_interactions[key1].copy()
            result["source"] = "fallback_database"
            result["drug1"] = drug1
            result["drug2"] = drug2
            return result
        
        if key2 in known_interactions:
            result = known_interactions[key2].copy()
            result["source"] = "fallback_database"
            result["drug1"] = drug1
            result["drug2"] = drug2
            return result
        
        return {
            "found": False,
            "severity": "none",
            "description": None,
            "source": "fallback_database",
            "drug1": drug1,
            "drug2": drug2
        }
    
    async def check_interaction(
        self, 
        drug1: str, 
        drug2: str
    ) -> Dict[str, Any]:
        """
        Main method to check drug interactions.
        
        1. Normalizes both drug names
        2. Checks FDA database for interactions
        3. Returns combined result
        
        Args:
            drug1: First drug name (brand or generic)
            drug2: Second drug name (brand or generic)
            
        Returns:
            Complete interaction check result
        """
        # Normalize drug names
        norm1 = await self.normalize_drug_name(drug1)
        norm2 = await self.normalize_drug_name(drug2)
        
        # Check for interaction using normalized names
        interaction = await self.check_fda_interaction(
            norm1["normalized"],
            norm2["normalized"]
        )
        
        return {
            "drug1": {
                "input": drug1,
                "normalized": norm1["normalized"].title(),
                "found": norm1["found"]
            },
            "drug2": {
                "input": drug2,
                "normalized": norm2["normalized"].title(),
                "found": norm2["found"]
            },
            "interaction": interaction
        }


# Singleton instance
drug_service = DrugInteractionService()
