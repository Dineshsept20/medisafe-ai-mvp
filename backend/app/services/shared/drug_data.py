"""
Shared drug data for MediSafe AI services.

Single source of truth for brand-to-generic mappings, spelling corrections,
drug categories, and search data. Used by drug_service, rxnorm_service, and routes.
"""

from typing import Dict, List, Optional, Any, Set


# Comprehensive brand name to generic name mappings.
# This is the canonical mapping used across all services.
BRAND_TO_GENERIC: Dict[str, str] = {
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

    # Biologics
    "humira": "adalimumab",
    "enbrel": "etanercept",
    "remicade": "infliximab",
}

# Common misspellings and typos -> corrected form
SPELLING_CORRECTIONS: Dict[str, str] = {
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

# Drug categories for search/display purposes
DRUG_CATEGORIES: Dict[str, str] = {
    "acetaminophen": "Pain Relief",
    "ibuprofen": "Pain Relief/Anti-inflammatory",
    "naproxen": "Pain Relief/Anti-inflammatory",
    "aspirin": "Pain Relief/Blood Thinner",
    "celecoxib": "Pain Relief/Anti-inflammatory",
    "lisinopril": "Blood Pressure (ACE Inhibitor)",
    "ramipril": "Blood Pressure (ACE Inhibitor)",
    "enalapril": "Blood Pressure (ACE Inhibitor)",
    "losartan": "Blood Pressure (ARB)",
    "valsartan": "Blood Pressure (ARB)",
    "metoprolol": "Blood Pressure/Heart (Beta Blocker)",
    "atenolol": "Blood Pressure/Heart (Beta Blocker)",
    "propranolol": "Blood Pressure/Heart (Beta Blocker)",
    "amlodipine": "Blood Pressure (Calcium Blocker)",
    "diltiazem": "Blood Pressure (Calcium Blocker)",
    "warfarin": "Blood Thinner",
    "clopidogrel": "Blood Thinner",
    "apixaban": "Blood Thinner",
    "rivaroxaban": "Blood Thinner",
    "atorvastatin": "Cholesterol (Statin)",
    "simvastatin": "Cholesterol (Statin)",
    "rosuvastatin": "Cholesterol (Statin)",
    "metformin": "Diabetes",
    "sitagliptin": "Diabetes",
    "semaglutide": "Diabetes",
    "omeprazole": "Acid Reflux (PPI)",
    "esomeprazole": "Acid Reflux (PPI)",
    "pantoprazole": "Acid Reflux (PPI)",
    "famotidine": "Acid Reflux",
    "levothyroxine": "Thyroid",
    "furosemide": "Diuretic",
    "spironolactone": "Diuretic",
    "hydrochlorothiazide": "Diuretic",
    "alprazolam": "Anxiety",
    "diazepam": "Anxiety/Muscle Relaxant",
    "lorazepam": "Anxiety",
    "zolpidem": "Sleep Aid",
    "fluoxetine": "Antidepressant (SSRI)",
    "sertraline": "Antidepressant (SSRI)",
    "escitalopram": "Antidepressant (SSRI)",
    "venlafaxine": "Antidepressant (SNRI)",
    "duloxetine": "Antidepressant (SNRI)",
    "bupropion": "Antidepressant",
    "amoxicillin": "Antibiotic",
    "azithromycin": "Antibiotic",
    "ciprofloxacin": "Antibiotic",
    "prednisone": "Steroid",
    "cetirizine": "Allergy",
    "loratadine": "Allergy",
    "diphenhydramine": "Allergy/Sleep",
    "montelukast": "Asthma/Allergies",
    "albuterol": "Asthma/COPD",
    "gabapentin": "Nerve Pain/Seizures",
    "pregabalin": "Nerve Pain/Seizures",
}


def get_generic_names() -> Set[str]:
    """Return the set of all known generic drug names."""
    return set(BRAND_TO_GENERIC.values())


def correct_spelling(drug_name: str) -> str:
    """Correct common misspellings. Returns lowercase corrected form."""
    drug_lower = drug_name.lower().strip()
    return SPELLING_CORRECTIONS.get(drug_lower, drug_lower)


def local_normalize(drug_name: str) -> Optional[Dict[str, Any]]:
    """
    Attempt local normalization using brand-to-generic mapping.

    Returns None if not found locally. Applies spelling correction first.
    """
    drug_lower = drug_name.lower().strip()

    corrected = correct_spelling(drug_lower)
    was_corrected = corrected != drug_lower

    # Check brand to generic mapping
    if corrected in BRAND_TO_GENERIC:
        return {
            "original": drug_name,
            "normalized": BRAND_TO_GENERIC[corrected],
            "corrected_from": drug_lower if was_corrected else None,
            "confidence": 1.0 if not was_corrected else 0.9,
            "found": True,
            "source": "local_mapping",
            "is_brand_name": True,
        }

    # Check if it's already a generic name in our database
    generic_names = get_generic_names()
    if corrected in generic_names:
        return {
            "original": drug_name,
            "normalized": corrected,
            "corrected_from": drug_lower if was_corrected else None,
            "confidence": 1.0 if not was_corrected else 0.9,
            "found": True,
            "source": "local_mapping",
            "is_brand_name": False,
        }

    return None


def get_common_drugs_for_search() -> List[Dict[str, str]]:
    """
    Build the drug search list from the canonical mapping.

    Returns a list of dicts with 'name', 'generic', and 'category' keys,
    suitable for the autocomplete search endpoint.
    """
    results: List[Dict[str, str]] = []
    seen_names: Set[str] = set()

    # Add generic names first
    for generic in sorted(set(BRAND_TO_GENERIC.values())):
        category = DRUG_CATEGORIES.get(generic, "Medication")
        name_title = generic.title()
        if name_title not in seen_names:
            results.append({
                "name": name_title,
                "generic": name_title,
                "category": category,
            })
            seen_names.add(name_title)

    # Add brand names with their generic equivalents
    for brand, generic in sorted(BRAND_TO_GENERIC.items()):
        brand_title = brand.title()
        generic_title = generic.title()
        if brand_title not in seen_names and brand_title != generic_title:
            category = DRUG_CATEGORIES.get(generic, "Medication")
            results.append({
                "name": brand_title,
                "generic": generic_title,
                "category": category,
            })
            seen_names.add(brand_title)

    return results
