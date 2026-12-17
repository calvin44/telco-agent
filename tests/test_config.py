import pytest
from pydantic import ValidationError

from telco_agent.config import get_settings


def test_loads_from_env() -> None:
    settings = get_settings()
    assert settings.openai_api_key.get_secret_value() == "test-dummy-key"


def test_default_model_applied() -> None:
    assert get_settings().openai_model == "gpt-6.2-sol"


def test_model_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    assert get_settings().openai_model == "gpt-6-luna"


def test_missing_api_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY")
    with pytest.raises(ValidationError):
        get_settings()


def test_default_reasoning_effort_is_low() -> None:
    assert get_settings().openai_analysis_reasoning_effort == "low"


def test_invalid_reasoning_effort_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_ANALYSIS_REASONING_EFFORT", "lwo")
    with pytest.raises(ValidationError):
        get_settings()


def test_api_key_not_in_repr() -> None:
    settings = get_settings()
    assert "test-dummy-key" not in repr(settings)
    assert "test-dummy-key" not in str(settings)
