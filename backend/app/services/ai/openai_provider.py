import json
from typing import Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.errors import AIProviderUnavailableError, AIResponseValidationError
from app.services.ai.base import LLMProvider

T = TypeVar("T", bound=BaseModel)


class OpenAIProvider(LLMProvider):
    """Modular OpenAI provider adapter ready when LLM_PROVIDER=openai."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        timeout_seconds: int = 45,
    ) -> None:
        self.api_key = api_key.strip()
        self.model = model
        self.timeout_seconds = timeout_seconds

    @property
    def provider_name(self) -> str:
        return "openai"

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
    ) -> T:
        if not self.api_key:
            raise AIProviderUnavailableError(
                "OpenAI API key is not configured. Set OPENAI_API_KEY in the backend environment. Your original request has been preserved."
            )
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "temperature": 0.1,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                if resp.status_code == 429:
                    raise AIProviderUnavailableError(
                        "OpenAI API rate limit reached. Your original request has been preserved."
                    )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
        except AIProviderUnavailableError:
            raise
        except Exception as exc:
            raise AIProviderUnavailableError(
                "OpenAI service is unavailable. Your original request has been preserved."
            ) from exc

        try:
            return response_model.model_validate(json.loads(content))
        except (json.JSONDecodeError, ValidationError) as exc:
            raise AIResponseValidationError(
                "OpenAI returned invalid structured JSON. Your original request has been preserved."
            ) from exc
