import json
import re
import time
from typing import Type, TypeVar

from pydantic import BaseModel, ValidationError

from app.core.errors import AIProviderUnavailableError, AIResponseValidationError
from app.services.ai.base import LLMProvider

T = TypeVar("T", bound=BaseModel)


class GeminiProvider(LLMProvider):
    """Google Gemini structured JSON provider with lazy SDK init, retries, timeout, and Pydantic validation."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        timeout_seconds: int = 45,
        max_retries: int = 2,
    ) -> None:
        self.api_key = api_key.strip()
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._client = None

    def _get_client(self):
        if not self.api_key:
            return None
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self.api_key)
        return self._client

    @property
    def provider_name(self) -> str:
        return "gemini"

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
    ) -> T:
        client = self._get_client()
        if not client:
            raise AIProviderUnavailableError(
                "Gemini API key is not configured. Set GEMINI_API_KEY in the backend environment. Your original request has been preserved."
            )

        from google.genai import errors as genai_errors
        from google.genai import types

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                config = types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.1,
                    response_mime_type="application/json",
                    response_schema=response_model,
                    http_options=types.HttpOptions(timeout=self.timeout_seconds * 1000),
                )
                response = client.models.generate_content(
                    model=self.model,
                    contents=user_prompt,
                    config=config,
                )
                raw_text = (response.text or "").strip()
                if not raw_text:
                    raise AIResponseValidationError(
                        "Gemini returned an empty response. Your original request has been preserved."
                    )
                parsed = self._parse_and_validate(raw_text, response_model)
                return parsed
            except AIResponseValidationError as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise
            except genai_errors.APIError as exc:
                last_error = exc
                status_code = getattr(exc, "code", None)
                # Retry transient 429 rate-limit or 5xx errors
                if status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                if status_code == 429:
                    raise AIProviderUnavailableError(
                        "Gemini API rate limit exceeded. Please try again shortly. Your original request has been preserved."
                    ) from exc
                raise AIProviderUnavailableError(
                    "Gemini API request failed. Your original request has been preserved."
                ) from exc
            except Exception as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(0.75 * (attempt + 1))
                    continue
                raise AIProviderUnavailableError(
                    "Unable to reach Gemini AI service (timeout or network error). Your original request has been preserved."
                ) from exc

        raise AIProviderUnavailableError(
            f"AI analysis failed after retries: {last_error}. Your original request has been preserved."
        )

    @staticmethod
    def _parse_and_validate(raw_text: str, response_model: Type[T]) -> T:
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise AIResponseValidationError(
                "AI response was not valid JSON. Your original request has been preserved."
            ) from exc
        try:
            return response_model.model_validate(data)
        except ValidationError as exc:
            raise AIResponseValidationError(
                "AI structured output failed schema validation. Your original request has been preserved.",
                details={"errors": exc.errors()[:5]},
            ) from exc
