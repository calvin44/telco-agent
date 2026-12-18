"""Application settings, loaded from environment variables and an optional `.env` file.

Provider-specific fields are prefixed (`openai_*`) so another provider can be added later
alongside them, with an `llm_provider` selector choosing which one is active.
"""

from functools import lru_cache

from openai.types.shared import ReasoningEffort
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: SecretStr
    openai_model: str = "gpt-6.2-sol"
    # Reasoning effort for classification calls. "low" is the lowest level gpt-6.2-sol accepts
    # (it rejects "none" and "minimal"); other models may accept a lower one.
    openai_analysis_reasoning_effort: ReasoningEffort = "low"
    log_level: str = "INFO"
    # Base URL of the telco CRM/billing backend (the fake one in development).
    telco_backend_base_url: str = "http://localhost:8001"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings (cached). Use as a FastAPI dependency."""
    # Fields come from the environment / .env, which pyright can't see.
    return Settings()  # pyright: ignore[reportCallIssue]
