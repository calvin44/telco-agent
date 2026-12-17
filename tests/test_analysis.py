from typing import Any
from unittest.mock import MagicMock

import httpx2
import openai
import pytest
from openai.types.responses import ResponseOutputRefusal
from openai.types.responses.parsed_response import (
    ParsedResponse,
    ParsedResponseOutputMessage,
    ParsedResponseOutputText,
)
from openai.types.responses.response import IncompleteDetails
from pydantic import ValidationError

from telco_agent.analysis import (
    AnalysisAPIError,
    AnalysisError,
    AnalysisRefusedError,
    MessageAnalysis,
    analyze_message,
)
from telco_agent.config import Settings, get_settings

BILL_QUESTION = "Kenapa tagihan saya bulan ini naik 50 ribu?"
EXPECTED = MessageAnalysis(
    language="id",
    intent="bill_explanation",
    urgency="normal",
    confidence=0.92,
    summary="Customer asks why this month's bill went up by 50,000 rupiah.",
)


def _response(content: list[Any], status: str = "completed", **extra: Any) -> ParsedResponse:
    message = ParsedResponseOutputMessage.model_construct(
        id="msg_1", type="message", role="assistant", status="completed", content=content
    )
    return ParsedResponse.model_construct(id="resp_1", status=status, output=[message], **extra)


def _parsed_text(analysis: MessageAnalysis) -> ParsedResponseOutputText:
    return ParsedResponseOutputText.model_construct(
        type="output_text", text=analysis.model_dump_json(), annotations=[], parsed=analysis
    )


def _client(**parse_kwargs: Any) -> MagicMock:
    client = MagicMock()
    client.responses.parse.configure_mock(**parse_kwargs)
    return client


@pytest.fixture
def settings() -> Settings:
    return get_settings()


def test_returns_parsed_analysis(settings: Settings) -> None:
    client = _client(return_value=_response([_parsed_text(EXPECTED)]))

    result = analyze_message(BILL_QUESTION, client=client, settings=settings)

    assert result == EXPECTED
    kwargs = client.responses.parse.call_args.kwargs
    assert kwargs["model"] == settings.openai_model
    assert kwargs["text_format"] is MessageAnalysis
    assert kwargs["input"] == BILL_QUESTION
    assert kwargs["store"] is False
    assert kwargs["reasoning"] == {"effort": "low"}


def test_refusal_raises(settings: Settings) -> None:
    refusal = ResponseOutputRefusal(type="refusal", refusal="I can't help with that.")
    client = _client(return_value=_response([refusal]))

    with pytest.raises(AnalysisRefusedError) as exc_info:
        analyze_message("something", client=client, settings=settings)

    assert exc_info.value.refusal == "I can't help with that."


_REQUEST = httpx2.Request("POST", "https://example.invalid/v1/responses")


@pytest.mark.parametrize(
    "error",
    [
        openai.APIConnectionError(request=_REQUEST),
        openai.RateLimitError(
            "Rate limit reached",
            response=httpx2.Response(429, request=_REQUEST),
            body=None,
        ),
    ],
    ids=["connection", "rate_limit"],
)
def test_api_error_is_wrapped(settings: Settings, error: openai.APIError) -> None:
    client = _client(side_effect=error)

    with pytest.raises(AnalysisAPIError) as exc_info:
        analyze_message(BILL_QUESTION, client=client, settings=settings)

    assert exc_info.value.__cause__ is error


@pytest.mark.parametrize("text", ["", "   \n"])
def test_blank_message_rejected_without_api_call(settings: Settings, text: str) -> None:
    client = _client()

    with pytest.raises(ValueError):
        analyze_message(text, client=client, settings=settings)

    client.responses.parse.assert_not_called()


def test_incomplete_response_raises(settings: Settings) -> None:
    response = _response(
        [],
        status="incomplete",
        incomplete_details=IncompleteDetails(reason="max_output_tokens"),
    )
    client = _client(return_value=response)

    with pytest.raises(AnalysisError, match="max_output_tokens"):
        analyze_message(BILL_QUESTION, client=client, settings=settings)


def test_missing_parsed_output_raises(settings: Settings) -> None:
    client = _client(return_value=_response([]))

    with pytest.raises(AnalysisError, match="no parsed analysis"):
        analyze_message(BILL_QUESTION, client=client, settings=settings)


def test_invalid_model_output_raises(settings: Settings) -> None:
    error = ValidationError.from_exception_data("MessageAnalysis", [])
    client = _client(side_effect=error)

    with pytest.raises(AnalysisError, match="did not match"):
        analyze_message(BILL_QUESTION, client=client, settings=settings)


@pytest.mark.parametrize(
    "override", [{"confidence": 1.5}, {"confidence": -0.1}, {"language": "fr"}]
)
def test_model_rejects_out_of_range_values(override: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        MessageAnalysis(**{**EXPECTED.model_dump(), **override})
