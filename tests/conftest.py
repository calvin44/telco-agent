from collections.abc import Iterator

import pytest

from telco_agent.config import get_settings


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Give every test a dummy key and point the OpenAI SDK at an unroutable URL.

    Tests must never reach the real OpenAI API; an accidental client call fails fast here.
    """
    monkeypatch.setenv("OPENAI_API_KEY", "test-dummy-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:9")
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
