"""Minimal OpenAI Responses API client for Build Week structured artifacts."""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass
from typing import TypeVar

import httpx
from pydantic import BaseModel

from ..settings import get_settings

T = TypeVar("T", bound=BaseModel)


class GPT56ClientError(RuntimeError):
    """Raised when a GPT-5.6 structured request cannot be completed."""

    def __init__(self, message: str, *, code: str = "model_api_error") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class GPT56Config:
    api_key: str
    model: str = "gpt-5.6"
    base_url: str = "https://api.openai.com/v1"
    timeout_seconds: int = 90

    @classmethod
    def from_env(cls) -> "GPT56Config":
        get_settings()  # Ensures backend/.env is loaded for direct Build Week calls.
        return cls(
            api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            model=os.getenv("OPENAI_BUILD_WEEK_MODEL", "gpt-5.6").strip() or "gpt-5.6",
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            timeout_seconds=int(os.getenv("OPENAI_BUILD_WEEK_TIMEOUT_SECONDS", "90")),
        )

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.model and self.base_url)

    @property
    def provider(self) -> str:
        base = self.base_url.lower()
        if "api.groq.com" in base:
            return "groq"
        if "api.openai.com" in base:
            return "openai"
        return "openai_compatible"

    @property
    def execution_mode(self) -> str:
        if self.provider == "groq":
            return "groq"
        if self.provider == "openai" and self.model.lower() == "gpt-5.6":
            return "openai_gpt_5_6"
        return "openai_compatible"


class GPT56StructuredClient:
    def __init__(self, config: GPT56Config | None = None) -> None:
        self.config = config or GPT56Config.from_env()
        self._request_count = 0
        self._request_count_lock = threading.Lock()

    @property
    def configured(self) -> bool:
        return self.config.configured

    @property
    def request_count(self) -> int:
        """Number of outbound HTTP attempts, including bounded retries."""
        with self._request_count_lock:
            return self._request_count

    def generate(
        self,
        response_model: type[T],
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> T:
        if not self.config.configured:
            raise GPT56ClientError(
                "The model API is not configured.", code="model_api_not_configured"
            )

        schema_name = response_model.__name__.lower()
        schema = _strict_json_schema(response_model.model_json_schema())
        payload = {
            "model": self.config.model,
            "instructions": system_prompt,
            "input": user_prompt,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "schema": schema,
                    "strict": True,
                }
            },
        }
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

        response = self._post_with_retry(headers=headers, payload=payload)

        try:
            data = response.json()
            if data.get("status") == "incomplete":
                details = data.get("incomplete_details") or {}
                reason = (
                    details.get("reason", "unknown")
                    if isinstance(details, dict)
                    else "unknown"
                )
                raise GPT56ClientError(
                    "The model API returned an incomplete structured response.",
                    code=f"incomplete_{_safe_code(reason)}",
                )
            text = _extract_output_text(data)
            return response_model.model_validate_json(text)
        except GPT56ClientError:
            raise
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            raise GPT56ClientError(
                "The model API returned an invalid structured response.",
                code="invalid_structured_response",
            ) from exc

    def _post_with_retry(self, *, headers: dict, payload: dict) -> httpx.Response:
        retries = _bounded_int(
            "OPENAI_BUILD_WEEK_HTTP_RETRIES", default=2, minimum=0, maximum=4
        )
        max_backoff = _bounded_float(
            "OPENAI_BUILD_WEEK_MAX_BACKOFF_SECONDS",
            default=2.0,
            minimum=0.0,
            maximum=10.0,
        )

        for attempt in range(retries + 1):
            try:
                with self._request_count_lock:
                    self._request_count += 1
                with httpx.Client(timeout=self.config.timeout_seconds) as client:
                    response = client.post(
                        f"{self.config.base_url}/responses",
                        headers=headers,
                        json=payload,
                    )
            except httpx.HTTPError as exc:
                if attempt >= retries:
                    raise GPT56ClientError(
                        "The model API request failed after bounded retries.",
                        code="model_api_transport_error",
                    ) from exc
                _sleep_before_retry(attempt, None, max_backoff)
                continue

            if response.status_code < 400:
                return response

            retryable = response.status_code == 429 or response.status_code >= 500
            if retryable and attempt < retries:
                _sleep_before_retry(
                    attempt, response.headers.get("retry-after"), max_backoff
                )
                continue

            request_id = response.headers.get("x-request-id", "unknown")
            code = (
                "model_api_rate_limited"
                if response.status_code == 429
                else f"model_api_http_{response.status_code}"
            )
            raise GPT56ClientError(
                f"The model API returned HTTP {response.status_code} "
                f"(request_id={request_id}).",
                code=code,
            )

        raise GPT56ClientError(
            "The model API request failed.", code="model_api_transport_error"
        )


def _extract_output_text(data: dict) -> str:
    direct = data.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct

    for item in data.get("output") or []:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        for content in item.get("content") or []:
            if not isinstance(content, dict) or content.get("type") != "output_text":
                continue
            text = content.get("text")
            if isinstance(text, str) and text.strip():
                return text
    raise ValueError("No output text in OpenAI response.")


def _sleep_before_retry(attempt: int, retry_after: str | None, maximum: float) -> None:
    delay = min(maximum, 0.25 * (2**attempt))
    if retry_after:
        try:
            delay = min(maximum, max(0.0, float(retry_after)))
        except ValueError:
            pass
    if delay > 0:
        time.sleep(delay)


def _bounded_int(name: str, *, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        value = default
    return max(minimum, min(maximum, value))


def _bounded_float(
    name: str, *, default: float, minimum: float, maximum: float
) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        value = default
    return max(minimum, min(maximum, value))


def _safe_code(value: object) -> str:
    text = str(value).strip().lower()
    return (
        "".join(character if character.isalnum() else "_" for character in text)[:40]
        or "unknown"
    )


def _strict_json_schema(schema: dict) -> dict:
    """Apply the closed-object requirement used by strict Responses APIs."""
    if schema.get("type") == "object":
        schema["additionalProperties"] = False
        properties = schema.get("properties")
        if isinstance(properties, dict):
            schema["required"] = list(properties)
    for value in schema.values():
        if isinstance(value, dict):
            _strict_json_schema(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    _strict_json_schema(item)
    return schema
