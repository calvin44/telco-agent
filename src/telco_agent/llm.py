"""Construction of LLM provider clients."""

from functools import lru_cache

from openai import OpenAI

from telco_agent.config import get_settings


@lru_cache
def get_openai_client() -> OpenAI:
    """Return the process-wide OpenAI client (cached). Use as a FastAPI dependency."""
    return OpenAI(api_key=get_settings().openai_api_key.get_secret_value())
