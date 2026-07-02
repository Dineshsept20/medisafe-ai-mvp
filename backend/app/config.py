"""
Configuration settings for MediSafe AI MVP.

Uses pydantic-settings to load configuration from environment variables
and .env file with type validation.
"""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application info
    app_name: str = "MediSafe AI MVP"
    app_version: str = "0.1.0"
    debug: bool = False
    
    # API settings
    api_v1_prefix: str = "/api"
    
    # CORS settings
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]
    
    # Database settings
    database_url: str = "sqlite+aiosqlite:///./data/interactions.db"
    
    # LLM settings
    llm_provider: str = "mock"  # Options: "mock", "ollama", "groq", "openai"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    openai_api_key: str = ""
    
    # Rate limiting
    rate_limit_per_minute: int = 30
    
    # Timeout settings (seconds)
    external_api_timeout: int = 10
    llm_timeout: int = 30
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Uses lru_cache to ensure settings are only loaded once.
    """
    return Settings()


# Create a global settings instance for easy access
settings = get_settings()
