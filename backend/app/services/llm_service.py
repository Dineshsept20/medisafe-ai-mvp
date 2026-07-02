"""
LLM Service for MediSafe AI MVP.

Provides AI-powered explanations for drug interactions in plain English.
Supports multiple providers: mock (default), ollama, groq, openai.
"""

import logging
from typing import Dict, Any
from abc import ABC, abstractmethod
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    async def generate_explanation(
        self, 
        drug1: str, 
        drug2: str, 
        interaction_data: Dict[str, Any]
    ) -> str:
        """Generate a plain-English explanation of a drug interaction."""
        pass


class MockLLMProvider(BaseLLMProvider):
    """
    Mock LLM provider for development and testing.
    
    Returns pre-written explanations without requiring external services.
    """
    
    async def generate_explanation(
        self, 
        drug1: str, 
        drug2: str, 
        interaction_data: Dict[str, Any]
    ) -> str:
        """Generate a mock explanation based on severity."""
        
        severity = interaction_data.get("severity", "unknown")
        description = interaction_data.get("description", "")
        
        if severity == "major":
            return self._generate_major_explanation(drug1, drug2, description)
        elif severity == "moderate":
            return self._generate_moderate_explanation(drug1, drug2, description)
        elif severity == "minor":
            return self._generate_minor_explanation(drug1, drug2, description)
        else:
            return self._generate_no_interaction_explanation(drug1, drug2)
    
    def _generate_major_explanation(self, drug1: str, drug2: str, description: str) -> str:
        """Generate explanation for major interactions."""
        base = f"""⚠️ **IMPORTANT WARNING**: Taking {drug1} and {drug2} together is potentially dangerous.

**What this means for you:**
This combination has a HIGH risk of causing serious side effects. The interaction between these two medications can significantly affect how your body processes them, potentially leading to harmful effects.

**Key concerns:**
"""
        
        # Add specific concerns based on drug combination
        if "bleeding" in description.lower():
            base += "• **Increased bleeding risk**: This combination can thin your blood excessively, making bleeding harder to stop.\n"
            base += "• Watch for: unusual bruising, blood in urine/stool, prolonged bleeding from cuts, severe headaches.\n"
        
        if "blood pressure" in description.lower() or "antihypertensive" in description.lower():
            base += "• **Blood pressure changes**: The effectiveness of your blood pressure medication may be reduced.\n"
            base += "• This could lead to uncontrolled high blood pressure and increased heart risk.\n"
        
        base += """
**What you should do:**
1. 🚫 **Do not take these together** without explicit approval from your doctor
2. 📞 **Contact your healthcare provider** immediately to discuss alternatives
3. 📋 **Bring both medications** to your next appointment
4. ❓ **Ask about** safer alternatives that won't interact

*Remember: Your safety is the priority. When in doubt, always consult a healthcare professional.*"""
        
        return base
    
    def _generate_moderate_explanation(self, drug1: str, drug2: str, description: str) -> str:
        """Generate explanation for moderate interactions."""
        base = f"""⚡ **Caution Advised**: Taking {drug1} and {drug2} together requires care.

**What this means for you:**
While these medications can sometimes be used together, there's a moderate risk of interaction. Your doctor may need to adjust doses or monitor you more closely.

**Potential concerns:**
"""
        
        if "nsaid" in description.lower() or "anti-inflammatory" in description.lower():
            base += "• NSAIDs (like ibuprofen) may reduce the effectiveness of some blood pressure medications.\n"
            base += "• Long-term use together may affect kidney function.\n"
        
        if "stomach" in description.lower() or "gastrointestinal" in description.lower():
            base += "• Increased risk of stomach irritation or ulcers.\n"
            base += "• Consider taking with food to minimize stomach upset.\n"
        
        base += """
**What you should do:**
1. 👨‍⚕️ **Tell your doctor** about both medications at your next visit
2. ⏰ **Consider timing**: Taking medications at different times may reduce interaction
3. 📊 **Monitor yourself** for any unusual symptoms
4. 💊 **Don't stop medications** suddenly without consulting your doctor

*This interaction is manageable with proper medical supervision.*"""
        
        return base
    
    def _generate_minor_explanation(self, drug1: str, drug2: str, description: str) -> str:
        """Generate explanation for minor interactions."""
        return f"""ℹ️ **Low Risk**: The interaction between {drug1} and {drug2} is generally minor.

**What this means for you:**
While there is a potential interaction, it's typically not clinically significant for most people. However, everyone's body is different.

**What to know:**
• This combination is often safe when used as directed
• Minor interactions may slightly affect how one medication works
• Most people don't experience noticeable effects

**What you should do:**
1. ✅ Continue taking as prescribed unless you notice problems
2. 📝 Mention both medications to your pharmacist for their records
3. 👀 Be aware of any unusual symptoms
4. 📞 Contact your doctor if you have concerns

*When in doubt, a quick call to your pharmacist can provide personalized guidance.*"""
    
    def _generate_no_interaction_explanation(self, drug1: str, drug2: str) -> str:
        """Generate explanation when no interaction is found."""
        return f"""✅ **Good News**: No significant interaction found between {drug1} and {drug2}.

**What this means:**
Based on available data, these medications are generally safe to take together. No major interactions have been reported in medical databases.

**However, please note:**
• This doesn't guarantee zero interaction for everyone
• Your individual health conditions may affect how medications work together
• New research may identify interactions not currently known

**Recommendations:**
1. ✅ You can generally take these together as prescribed
2. 📋 Always inform your healthcare providers of ALL medications you take
3. 🔍 This includes over-the-counter drugs, supplements, and vitamins
4. ❓ Ask your pharmacist if you have any concerns

*This check is for informational purposes. Always follow your healthcare provider's instructions.*"""


class OllamaLLMProvider(BaseLLMProvider):
    """
    Ollama LLM provider for local LLM inference.
    
    Requires Ollama to be installed and running locally.
    """
    
    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
    
    async def generate_explanation(
        self, 
        drug1: str, 
        drug2: str, 
        interaction_data: Dict[str, Any]
    ) -> str:
        """Generate explanation using local Ollama model."""
        severity = interaction_data.get("severity", "unknown")
        description = interaction_data.get("description", "No description available")
        
        prompt = f"""You are a helpful medical information assistant. Explain this drug interaction in simple, plain English that a patient can understand.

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
Format your response with emoji indicators and clear sections."""

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    explanation = data.get("response")
                    if not explanation:
                        logger.warning("Ollama returned empty response, falling back to mock")
                        mock = MockLLMProvider()
                        return await mock.generate_explanation(drug1, drug2, interaction_data)
                    return explanation
                else:
                    logger.warning(f"Ollama API returned status {response.status_code}: {response.text[:200]}, falling back to mock")
                    mock = MockLLMProvider()
                    return await mock.generate_explanation(drug1, drug2, interaction_data)
                    
        except httpx.TimeoutException:
            logger.warning(f"Ollama API timed out for {drug1} + {drug2}, falling back to mock")
            mock = MockLLMProvider()
            return await mock.generate_explanation(drug1, drug2, interaction_data)
        except Exception as e:
            logger.warning(f"Ollama error for {drug1} + {drug2}: {e}, falling back to mock")
            mock = MockLLMProvider()
            return await mock.generate_explanation(drug1, drug2, interaction_data)


class GroqLLMProvider(BaseLLMProvider):
    """
    Groq LLM provider for fast cloud inference.
    
    Requires GROQ_API_KEY environment variable.
    Free tier available at https://console.groq.com
    """
    
    def __init__(self):
        self.api_key = settings.groq_api_key
        self.model = settings.groq_model
    
    async def generate_explanation(
        self, 
        drug1: str, 
        drug2: str, 
        interaction_data: Dict[str, Any]
    ) -> str:
        """Generate explanation using Groq API."""
        if not self.api_key:
            logger.warning("Groq API key not configured, falling back to mock")
            mock = MockLLMProvider()
            return await mock.generate_explanation(drug1, drug2, interaction_data)
        
        severity = interaction_data.get("severity", "unknown")
        description = interaction_data.get("description", "No description available")
        
        prompt = f"""You are a helpful medical information assistant. Explain this drug interaction in simple, plain English that a patient can understand.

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

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "user", "content": prompt}
                        ],
                        "max_tokens": 1000,
                        "temperature": 0.7
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    try:
                        return data["choices"][0]["message"]["content"]
                    except (KeyError, IndexError, TypeError) as parse_err:
                        logger.warning(f"Groq returned unexpected response structure: {parse_err}, falling back to mock")
                        mock = MockLLMProvider()
                        return await mock.generate_explanation(drug1, drug2, interaction_data)
                else:
                    logger.warning(f"Groq API returned status {response.status_code}: {response.text[:200]}, falling back to mock")
                    mock = MockLLMProvider()
                    return await mock.generate_explanation(drug1, drug2, interaction_data)
                    
        except httpx.TimeoutException:
            logger.warning(f"Groq API timed out for {drug1} + {drug2}, falling back to mock")
            mock = MockLLMProvider()
            return await mock.generate_explanation(drug1, drug2, interaction_data)
        except Exception as e:
            logger.warning(f"Groq error for {drug1} + {drug2}: {e}, falling back to mock")
            mock = MockLLMProvider()
            return await mock.generate_explanation(drug1, drug2, interaction_data)


class LLMService:
    """
    Main LLM service that routes to the configured provider.
    
    Supports: mock, ollama, groq, openai
    Configure via LLM_PROVIDER environment variable.
    """
    
    def __init__(self):
        self.provider = self._get_provider()
        logger.info(f"LLM Service initialized with provider: {settings.llm_provider}")
    
    def _get_provider(self) -> BaseLLMProvider:
        """Get the configured LLM provider."""
        provider_name = settings.llm_provider.lower()
        
        if provider_name == "ollama":
            return OllamaLLMProvider()
        elif provider_name == "groq":
            return GroqLLMProvider()
        elif provider_name == "openai":
            # TODO: Implement OpenAI provider
            logger.warning("OpenAI provider not implemented, using mock")
            return MockLLMProvider()
        else:
            return MockLLMProvider()
    
    async def generate_explanation(
        self, 
        drug1: str, 
        drug2: str, 
        interaction_data: Dict[str, Any]
    ) -> str:
        """
        Generate a plain-English explanation of a drug interaction.
        
        Args:
            drug1: First drug name
            drug2: Second drug name
            interaction_data: Dict containing severity, description, etc.
            
        Returns:
            Human-readable explanation string
        """
        try:
            return await self.provider.generate_explanation(
                drug1, drug2, interaction_data
            )
        except Exception as e:
            logger.warning(
                f"LLM provider '{settings.llm_provider}' failed for {drug1} + {drug2}: {e}, "
                f"falling back to mock"
            )
            mock = MockLLMProvider()
            return await mock.generate_explanation(drug1, drug2, interaction_data)


# Singleton instance
llm_service = LLMService()
