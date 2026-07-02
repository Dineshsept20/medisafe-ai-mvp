"""
Shared LLM utilities for MediSafe AI services.

Provides common prompt templates and fallback logic used by
multiple LLM providers.
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


def build_interaction_prompt(
    drug1: str,
    drug2: str,
    interaction_data: Dict[str, Any],
) -> str:
    """
    Build a standardized prompt for drug interaction explanation.

    Used by all LLM providers (Ollama, Groq, OpenAI) to ensure
    consistent prompt quality.

    Args:
        drug1: First drug name.
        drug2: Second drug name.
        interaction_data: Dict containing severity, description, etc.

    Returns:
        Formatted prompt string.
    """
    severity = interaction_data.get("severity", "unknown")
    description = interaction_data.get("description", "No description available")

    return f"""You are a helpful medical information assistant. Explain this drug interaction in simple, plain English that a patient can understand.

Drug 1: {drug1}
Drug 2: {drug2}
Severity: {severity}
Medical Description: {description}

Please provide:
1. A clear explanation of what happens when these drugs interact
2. Why this matters for the patient's health
3. What symptoms to watch for
4. Recommended actions

Keep the explanation friendly, non-alarming but appropriately serious based on severity, and avoid overly technical medical jargon.
Use emoji indicators for visual clarity and organize with clear sections."""


async def fallback_to_mock(
    drug1: str,
    drug2: str,
    interaction_data: Dict[str, Any],
) -> str:
    """
    Generate explanation using the mock provider as a fallback.

    Called when a real LLM provider fails (timeout, API error, etc.)
    to ensure the user always gets a response.

    Args:
        drug1: First drug name.
        drug2: Second drug name.
        interaction_data: Dict containing severity, description, etc.

    Returns:
        Mock-generated explanation string.
    """
    from app.services.llm_service import MockLLMProvider

    logger.warning("Falling back to mock LLM provider")
    mock = MockLLMProvider()
    return await mock.generate_explanation(drug1, drug2, interaction_data)
