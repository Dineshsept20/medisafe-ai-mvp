"""
RxNorm Service for MediSafe AI MVP.

Provides advanced drug name normalization, spelling correction,
and drug information lookup using the RxNorm API.
"""

import logging
from typing import Optional, Dict, Any, List
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class RxNormService:
    """
    Service for drug name normalization and lookup using RxNorm API.
    
    RxNorm is a standardized nomenclature for clinical drugs maintained by NLM.
    API Documentation: https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html
    
    All APIs are free with no authentication required.
    """
    
    # Expanded brand name to generic name mappings
    BRAND_TO_GENERIC = {
        # Pain Relief / NSAIDs
        "advil": "ibuprofen",
        "motrin": "ibuprofen",
        "aleve": "naproxen",
        "naprosyn": "naproxen",
        "tylenol": "acetaminophen",
        "aspirin": "aspirin",
        "bayer": "aspirin",
        "excedrin": "acetaminophen",
        "celebrex": "celecoxib",
        
        # Blood Pressure - ACE Inhibitors
        "zestril": "lisinopril",
        "prinivil": "lisinopril",
        "altace": "ramipril",
        "vasotec": "enalapril",
        "lotensin": "benazepril",
        "accupril": "quinapril",
        
        # Blood Pressure - ARBs
        "cozaar": "losartan",
        "diovan": "valsartan",
        "benicar": "olmesartan",
        "atacand": "candesartan",
        "avapro": "irbesartan",
        
        # Blood Pressure - Beta Blockers
        "lopressor": "metoprolol",
        "toprol": "metoprolol",
        "tenormin": "atenolol",
        "coreg": "carvedilol",
        "inderal": "propranolol",
        
        # Blood Pressure - Calcium Channel Blockers
        "norvasc": "amlodipine",
        "cardizem": "diltiazem",
        "procardia": "nifedipine",
        "calan": "verapamil",
        
        # Blood Thinners
        "coumadin": "warfarin",
        "jantoven": "warfarin",
        "plavix": "clopidogrel",
        "eliquis": "apixaban",
        "xarelto": "rivaroxaban",
        "pradaxa": "dabigatran",
        
        # Cholesterol - Statins
        "lipitor": "atorvastatin",
        "zocor": "simvastatin",
        "crestor": "rosuvastatin",
        "pravachol": "pravastatin",
        "lescol": "fluvastatin",
        "livalo": "pitavastatin",
        
        # Diabetes
        "glucophage": "metformin",
        "januvia": "sitagliptin",
        "jardiance": "empagliflozin",
        "farxiga": "dapagliflozin",
        "trulicity": "dulaglutide",
        "ozempic": "semaglutide",
        "victoza": "liraglutide",
        
        # Acid Reflux / GERD
        "prilosec": "omeprazole",
        "nexium": "esomeprazole",
        "prevacid": "lansoprazole",
        "protonix": "pantoprazole",
        "aciphex": "rabeprazole",
        "pepcid": "famotidine",
        "zantac": "ranitidine",
        
        # Thyroid
        "synthroid": "levothyroxine",
        "levoxyl": "levothyroxine",
        "armour thyroid": "thyroid",
        
        # Diuretics
        "lasix": "furosemide",
        "bumex": "bumetanide",
        "demadex": "torsemide",
        "aldactone": "spironolactone",
        
        # Anxiety / Sleep
        "xanax": "alprazolam",
        "valium": "diazepam",
        "ativan": "lorazepam",
        "klonopin": "clonazepam",
        "ambien": "zolpidem",
        "lunesta": "eszopiclone",
        "restoril": "temazepam",
        
        # Antidepressants - SSRIs
        "prozac": "fluoxetine",
        "zoloft": "sertraline",
        "lexapro": "escitalopram",
        "celexa": "citalopram",
        "paxil": "paroxetine",
        
        # Antidepressants - SNRIs
        "effexor": "venlafaxine",
        "cymbalta": "duloxetine",
        "pristiq": "desvenlafaxine",
        
        # Antidepressants - Other
        "wellbutrin": "bupropion",
        "remeron": "mirtazapine",
        "trazodone": "trazodone",
        
        # Antibiotics
        "amoxil": "amoxicillin",
        "augmentin": "amoxicillin-clavulanate",
        "zithromax": "azithromycin",
        "cipro": "ciprofloxacin",
        "levaquin": "levofloxacin",
        "keflex": "cephalexin",
        "bactrim": "sulfamethoxazole-trimethoprim",
        
        # Steroids
        "prednisone": "prednisone",
        "medrol": "methylprednisolone",
        "decadron": "dexamethasone",
        
        # Allergy
        "zyrtec": "cetirizine",
        "claritin": "loratadine",
        "allegra": "fexofenadine",
        "benadryl": "diphenhydramine",
        "flonase": "fluticasone",
        "nasonex": "mometasone",
        "singulair": "montelukast",
        
        # Asthma / COPD
        "ventolin": "albuterol",
        "proventil": "albuterol",
        "advair": "fluticasone-salmeterol",
        "symbicort": "budesonide-formoterol",
        "spiriva": "tiotropium",
        
        # Pain - Opioids
        "vicodin": "hydrocodone-acetaminophen",
        "norco": "hydrocodone-acetaminophen",
        "percocet": "oxycodone-acetaminophen",
        "oxycontin": "oxycodone",
        "morphine": "morphine",
        "dilaudid": "hydromorphone",
        "ultram": "tramadol",
        
        # Nerve Pain / Seizures
        "neurontin": "gabapentin",
        "lyrica": "pregabalin",
        "topamax": "topiramate",
        "lamictal": "lamotrigine",
        "keppra": "levetiracetam",
        
        # Muscle Relaxants
        "flexeril": "cyclobenzaprine",
        "robaxin": "methocarbamol",
        "soma": "carisoprodol",
        
        # ED Medications
        "viagra": "sildenafil",
        "cialis": "tadalafil",
        "levitra": "vardenafil",
        
        # Other Common
        "humira": "adalimumab",
        "enbrel": "etanercept",
        "remicade": "infliximab",
    }
    
    # Common misspellings and typos
    SPELLING_CORRECTIONS = {
        "advile": "advil",
        "adivl": "advil",
        "tylenole": "tylenol",
        "tylanol": "tylenol",
        "ibuprofin": "ibuprofen",
        "ibuprophen": "ibuprofen",
        "acetominophen": "acetaminophen",
        "acetomenophen": "acetaminophen",
        "asprin": "aspirin",
        "aspirn": "aspirin",
        "lisinpril": "lisinopril",
        "lisinoprol": "lisinopril",
        "warfrin": "warfarin",
        "warferin": "warfarin",
        "metforman": "metformin",
        "metformine": "metformin",
        "atorvastain": "atorvastatin",
        "simvastain": "simvastatin",
        "omeprazol": "omeprazole",
        "amoxicilin": "amoxicillin",
        "amoxacillin": "amoxicillin",
        "azithromicin": "azithromycin",
        "ciprofoxacin": "ciprofloxacin",
        "gabapentine": "gabapentin",
        "pregabaline": "pregabalin",
        "sertaline": "sertraline",
        "fluoxatine": "fluoxetine",
        "escitalopram": "escitalopram",
        "clopidogral": "clopidogrel",
        "levothyroxin": "levothyroxine",
        "amlodapine": "amlodipine",
        "losartain": "losartan",
        "metoprolal": "metoprolol",
        "prednezone": "prednisone",
        "predinsone": "prednisone",
        "albuterol": "albuterol",
        "albuteral": "albuterol",
    }
    
    def __init__(self):
        self.timeout = settings.external_api_timeout
        self.base_url = "https://rxnav.nlm.nih.gov/REST"
    
    def _correct_spelling(self, drug_name: str) -> str:
        """Correct common misspellings."""
        drug_lower = drug_name.lower().strip()
        return self.SPELLING_CORRECTIONS.get(drug_lower, drug_lower)
    
    def _local_normalize(self, drug_name: str) -> Optional[Dict[str, Any]]:
        """
        Attempt local normalization using brand-to-generic mapping.
        Returns None if not found locally.
        """
        drug_lower = drug_name.lower().strip()
        
        # Try spelling correction first
        corrected = self._correct_spelling(drug_lower)
        was_corrected = corrected != drug_lower
        
        # Check brand to generic mapping
        if corrected in self.BRAND_TO_GENERIC:
            return {
                "original": drug_name,
                "normalized": self.BRAND_TO_GENERIC[corrected],
                "corrected_from": drug_lower if was_corrected else None,
                "confidence": 1.0 if not was_corrected else 0.9,
                "found": True,
                "source": "local_mapping",
                "is_brand_name": True
            }
        
        # Check if it's already a generic name in our database
        generic_names = set(self.BRAND_TO_GENERIC.values())
        if corrected in generic_names:
            return {
                "original": drug_name,
                "normalized": corrected,
                "corrected_from": drug_lower if was_corrected else None,
                "confidence": 1.0 if not was_corrected else 0.9,
                "found": True,
                "source": "local_mapping",
                "is_brand_name": False
            }
        
        return None
    
    async def get_rxcui(self, drug_name: str) -> Optional[str]:
        """
        Get the RxNorm Concept Unique Identifier (RxCUI) for a drug.
        
        Args:
            drug_name: Drug name to look up
            
        Returns:
            RxCUI string or None if not found
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Try exact match first
                response = await client.get(
                    f"{self.base_url}/rxcui.json",
                    params={"name": drug_name, "search": 1}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    id_group = data.get("idGroup", {})
                    rxnorm_id = id_group.get("rxnormId")
                    
                    if rxnorm_id:
                        return rxnorm_id[0] if isinstance(rxnorm_id, list) else rxnorm_id
                
                # Try approximate match
                response = await client.get(
                    f"{self.base_url}/approximateTerm.json",
                    params={"term": drug_name, "maxEntries": 1}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    candidates = data.get("approximateGroup", {}).get("candidate", [])
                    if candidates:
                        return candidates[0].get("rxcui")
                        
        except Exception as e:
            logger.warning(f"Error getting RxCUI for {drug_name}: {e}")
        
        return None
    
    async def get_drug_info(self, rxcui: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed drug information from RxCUI.
        
        Args:
            rxcui: RxNorm Concept Unique Identifier
            
        Returns:
            Dict with drug name, type, and related info
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Get properties
                response = await client.get(
                    f"{self.base_url}/rxcui/{rxcui}/properties.json"
                )
                
                if response.status_code == 200:
                    data = response.json()
                    props = data.get("properties", {})
                    return {
                        "rxcui": rxcui,
                        "name": props.get("name"),
                        "synonym": props.get("synonym"),
                        "tty": props.get("tty"),  # Term type
                    }
                    
        except Exception as e:
            logger.warning(f"Error getting drug info for RxCUI {rxcui}: {e}")
        
        return None
    
    async def get_generic_name(self, rxcui: str) -> Optional[str]:
        """
        Get the generic (ingredient) name for a drug.
        
        Args:
            rxcui: RxNorm Concept Unique Identifier
            
        Returns:
            Generic drug name or None
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Get related ingredients
                response = await client.get(
                    f"{self.base_url}/rxcui/{rxcui}/related.json",
                    params={"tty": "IN"}  # IN = Ingredient
                )
                
                if response.status_code == 200:
                    data = response.json()
                    related_group = data.get("relatedGroup", {})
                    concept_groups = related_group.get("conceptGroup", [])
                    
                    for group in concept_groups:
                        concepts = group.get("conceptProperties", [])
                        if concepts:
                            return concepts[0].get("name", "").lower()
                            
        except Exception as e:
            logger.warning(f"Error getting generic name for RxCUI {rxcui}: {e}")
        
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
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/spellingsuggestions.json",
                    params={"name": drug_name}
                )
                
                if response.status_code == 200:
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
                        
        except Exception as e:
            logger.warning(f"Error getting spelling suggestions for {drug_name}: {e}")
        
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
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/approximateTerm.json",
                    params={"term": drug_name, "maxEntries": max_results}
                )
                
                if response.status_code == 200:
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
                        
        except Exception as e:
            logger.warning(f"Error getting approximate matches for {drug_name}: {e}")
        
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
        api_error = None
        try:
            rxcui = await self.get_rxcui(original)
            
            if rxcui:
                # Get generic name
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
                
                # If no generic found, get the drug info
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
                # Try to normalize the first suggestion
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
            api_error = f"RxNorm API error: {e}"
        
        # Fallback: Return original (lowercased) as normalized
        corrected = self._correct_spelling(original)
        result = {
            "original": original,
            "normalized": corrected,
            "confidence": 0.5,
            "found": False,
            "source": "fallback",
        }
        if api_error:
            result["api_error"] = api_error
        return result
    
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
                # Avoid duplicates
                name_lower = match["name"].lower() if match.get("name") else ""
                if not any(r.get("name", "").lower() == name_lower for r in results):
                    results.append({
                        "name": match["name"],
                        "rxcui": match.get("rxcui"),
                        "source": "rxnorm"
                    })
        except Exception as e:
            logger.warning(f"RxNorm search error: {e}")
        
        return results[:limit]


# Singleton instance
rxnorm_service = RxNormService()
