"""Shared utilities for MediSafe AI services."""

from app.services.shared.drug_data import (
    BRAND_TO_GENERIC,
    SPELLING_CORRECTIONS,
    DRUG_CATEGORIES,
    get_common_drugs_for_search,
    correct_spelling,
    local_normalize,
)
from app.services.shared.http_client import (
    create_api_client,
    safe_api_call,
)
from app.services.shared.llm_utils import (
    build_interaction_prompt,
    fallback_to_mock,
)

__all__ = [
    "BRAND_TO_GENERIC",
    "SPELLING_CORRECTIONS",
    "DRUG_CATEGORIES",
    "get_common_drugs_for_search",
    "correct_spelling",
    "local_normalize",
    "create_api_client",
    "safe_api_call",
    "build_interaction_prompt",
    "fallback_to_mock",
]
