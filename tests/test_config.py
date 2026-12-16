import pytest
from pydantic import ValidationError

from telco_agent.config import Settings


def test_loads_from_env() -> None:
    settings = Settings(_env_file=None)
    assert settings.openai_api_key.get_secret_value() == "test-dummy-key"


def test_default_model_applied() -> None:
    assert Settings(_env_file=None).openai_model == "gpt-6.2-sol"


def test_model_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    assert Settings(_env_file=None).openai_model == "gpt-6-luna"


def test_missing_api_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_api_key_not_in_repr() -> None:
    settings = Settings(_env_file=None)
    assert "test-dummy-key" not in repr(settings)
    assert "test-dummy-key" not in str(settings)
