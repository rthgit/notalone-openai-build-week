import pytest
from pydantic import BaseModel

from app.build_week import gpt56_client as client_module
from app.build_week.gpt56_client import (
    GPT56ClientError,
    GPT56Config,
    GPT56StructuredClient,
    _extract_output_text,
    _strict_json_schema,
)


def test_strict_schema_closes_every_object_and_requires_every_property() -> None:
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "nested": {
                "type": "object",
                "properties": {"enabled": {"type": "boolean"}},
            },
        },
    }

    strict = _strict_json_schema(schema)

    assert strict["additionalProperties"] is False
    assert strict["required"] == ["name", "nested"]
    nested = strict["properties"]["nested"]
    assert nested["additionalProperties"] is False
    assert nested["required"] == ["enabled"]


def test_output_extraction_ignores_reasoning_text() -> None:
    data = {
        "output": [
            {
                "type": "reasoning",
                "content": [{"type": "reasoning_text", "text": "internal analysis"}],
            },
            {
                "type": "message",
                "content": [{"type": "output_text", "text": '{"status":"ok"}'}],
            },
        ]
    }

    assert _extract_output_text(data) == '{"status":"ok"}'


def test_groq_configuration_has_honest_provider_attribution() -> None:
    config = GPT56Config(
        api_key="test-key",
        model="openai/gpt-oss-120b",
        base_url="https://api.groq.com/openai/v1",
    )

    assert config.provider == "groq"
    assert config.execution_mode == "groq"

class _StatusResponse(BaseModel):
    status: str


class _FakeResponse:
    def __init__(self, status_code: int, data: dict, headers: dict | None = None) -> None:
        self.status_code = status_code
        self._data = data
        self.headers = headers or {}

    def json(self) -> dict:
        return self._data


class _FakeHttpClient:
    responses: list[_FakeResponse] = []

    def __init__(self, **kwargs) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        pass

    def post(self, *args, **kwargs) -> _FakeResponse:
        return self.responses.pop(0)


def test_transient_rate_limit_retries_and_counts_http_attempts(monkeypatch) -> None:
    _FakeHttpClient.responses = [
        _FakeResponse(429, {}, {"retry-after": "0"}),
        _FakeResponse(200, {"output_text": '{"status":"ok"}'}),
    ]
    monkeypatch.setattr(client_module.httpx, "Client", _FakeHttpClient)
    monkeypatch.setenv("OPENAI_BUILD_WEEK_HTTP_RETRIES", "2")
    client = GPT56StructuredClient(
        GPT56Config(api_key="test-key", model="openai/gpt-oss-120b")
    )

    result = client.generate(
        _StatusResponse,
        system_prompt="Return a status.",
        user_prompt="Test input.",
    )

    assert result.status == "ok"
    assert client.request_count == 2


def test_incomplete_response_has_safe_provider_neutral_error(monkeypatch) -> None:
    _FakeHttpClient.responses = [
        _FakeResponse(
            200,
            {
                "status": "incomplete",
                "incomplete_details": {"reason": "max_output_tokens"},
            },
        )
    ]
    monkeypatch.setattr(client_module.httpx, "Client", _FakeHttpClient)
    client = GPT56StructuredClient(
        GPT56Config(api_key="test-key", model="openai/gpt-oss-120b")
    )

    with pytest.raises(GPT56ClientError) as error:
        client.generate(
            _StatusResponse,
            system_prompt="private system prompt",
            user_prompt="private user prompt",
        )

    assert error.value.code == "incomplete_max_output_tokens"
    assert "OpenAI" not in str(error.value)
    assert "private" not in str(error.value)
