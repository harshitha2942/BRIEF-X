from abc import ABC, abstractmethod
from pathlib import Path
from typing import Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts" / "v1"


def load_prompt(filename: str) -> str:
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {path}")
    return path.read_text(encoding="utf-8")


def wrap_untrusted_input(label: str, text: str) -> str:
    """Wrap client text in explicit tags so LLMs treat it strictly as data."""
    sanitized = text.replace("</client_request_data>", "[/client_request_data]")
    return f"<{label}>\n<client_request_data>\n{sanitized}\n</client_request_data>\n</{label}>"


class LLMProvider(ABC):
    """Modular interface for structured-output LLM providers (Gemini primary, OpenAI extensible)."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass

    @abstractmethod
    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
    ) -> T:
        pass
