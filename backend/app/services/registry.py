from functools import lru_cache

from app.services.ambiguity_detection_service import AmbiguityDetectionService
from app.services.brief_generation_service import BriefGenerationService
from app.services.classification_service import ClassificationService
from app.services.contradiction_detection_service import ContradictionDetectionService
from app.services.export_service import ExportService
from app.services.preprocessing_service import PreprocessingService
from app.services.proposal_generation_service import ProposalGenerationService
from app.services.question_generation_service import QuestionGenerationService
from app.services.requirement_extraction_service import RequirementExtractionService
from app.services.scope_generation_service import ScopeGenerationService
from app.services.semantic_similarity_service import SemanticSimilarityService
from app.services.text_extraction_service import TextExtractionService
from app.services.validation_service import ValidationService


@lru_cache(maxsize=1)
def get_preprocessing_service() -> PreprocessingService:
    """Return shared lazy-initialized PreprocessingService instance."""
    return PreprocessingService()


@lru_cache(maxsize=1)
def get_similarity_service() -> SemanticSimilarityService:
    """Return shared lazy-initialized SemanticSimilarityService instance."""
    return SemanticSimilarityService()


@lru_cache(maxsize=1)
def get_contradiction_service() -> ContradictionDetectionService:
    """Return shared lazy-initialized ContradictionDetectionService instance."""
    return ContradictionDetectionService()


@lru_cache(maxsize=1)
def get_ambiguity_service() -> AmbiguityDetectionService:
    """Return shared lazy-initialized AmbiguityDetectionService instance."""
    return AmbiguityDetectionService()


@lru_cache(maxsize=1)
def get_extraction_service() -> RequirementExtractionService:
    """Return shared RequirementExtractionService wired to shared preprocessor."""
    return RequirementExtractionService(preprocessor=get_preprocessing_service())


@lru_cache(maxsize=1)
def get_classification_service() -> ClassificationService:
    """Return shared ClassificationService wired to shared preprocessor/ambiguity helpers."""
    return ClassificationService(
        preprocessor=get_preprocessing_service(),
        ambiguity_detector=get_ambiguity_service(),
    )


@lru_cache(maxsize=1)
def get_question_service() -> QuestionGenerationService:
    """Return shared QuestionGenerationService wired to shared similarity helper."""
    return QuestionGenerationService(similarity_service=get_similarity_service())


@lru_cache(maxsize=1)
def get_validation_service() -> ValidationService:
    """Return shared ValidationService reusing single preprocessor/similarity/contradiction instances."""
    return ValidationService(
        preprocessor=get_preprocessing_service(),
        similarity=get_similarity_service(),
        contradiction_detector=get_contradiction_service(),
    )


@lru_cache(maxsize=1)
def get_brief_service() -> BriefGenerationService:
    return BriefGenerationService()


@lru_cache(maxsize=1)
def get_scope_service() -> ScopeGenerationService:
    return ScopeGenerationService()


@lru_cache(maxsize=1)
def get_proposal_service() -> ProposalGenerationService:
    return ProposalGenerationService()


@lru_cache(maxsize=1)
def get_export_service() -> ExportService:
    return ExportService()


@lru_cache(maxsize=1)
def get_text_extraction_service() -> TextExtractionService:
    return TextExtractionService()
