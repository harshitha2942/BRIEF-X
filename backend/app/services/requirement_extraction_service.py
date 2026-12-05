from typing import Tuple

from app.models.schemas import LLMAnalysisPayload, LLMNormalizedText
from app.services.ai.base import LLMProvider, load_prompt, wrap_untrusted_input
from app.services.preprocessing_service import PreprocessingService


class RequirementExtractionService:
    """Normalizes client requests and extracts structured requirements using a single structured LLM pass."""

    def __init__(self, preprocessor: PreprocessingService | None = None) -> None:
        self.preprocessor = preprocessor or PreprocessingService()

    def normalize_text(self, llm: LLMProvider, raw_request: str) -> str:
        pre_cleaned = self.preprocessor.normalize_whitespace(raw_request)
        system_prompt = load_prompt("normalize.txt")
        user_prompt = wrap_untrusted_input("raw_client_request", pre_cleaned)
        result = llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=LLMNormalizedText,
        )
        return self.preprocessor.normalize_whitespace(result.normalized_text)

    def extract_and_classify(
        self, llm: LLMProvider, raw_request: str, normalized_text: str | None = None
    ) -> Tuple[str, LLMAnalysisPayload]:
        cleaned_raw = self.preprocessor.normalize_whitespace(raw_request)
        pre_norm = normalized_text or cleaned_raw
        system_prompt = load_prompt("extract_and_classify.txt")
        user_prompt = (
            wrap_untrusted_input("original_client_request", cleaned_raw)
            + "\n\n"
            + wrap_untrusted_input("normalized_client_request", pre_norm)
        )
        payload = llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=LLMAnalysisPayload,
        )
        final_norm = self.preprocessor.normalize_whitespace(payload.normalized_text or pre_norm)
        return final_norm, payload
