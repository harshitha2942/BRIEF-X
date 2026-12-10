from typing import Any, Dict, List

from app.models.schemas import LLMExtractedRequirement, RequirementStatus
from app.services.ambiguity_detection_service import AmbiguityDetectionService
from app.services.preprocessing_service import PreprocessingService


class ClassificationService:
    """Enforces initial classification invariants and resolves source evidence character spans."""

    def __init__(
        self,
        preprocessor: PreprocessingService | None = None,
        ambiguity_detector: AmbiguityDetectionService | None = None,
    ) -> None:
        self.preprocessor = preprocessor or PreprocessingService()
        self.ambiguity_detector = ambiguity_detector or AmbiguityDetectionService()

    def prepare_requirements(
        self,
        extracted: List[LLMExtractedRequirement],
        raw_request: str,
        normalized_request: str,
        detected_language: str = "en",
        language_confidence: float = 1.0,
    ) -> List[Dict[str, Any]]:
        prepared: List[Dict[str, Any]] = []
        seen_codes: set[str] = set()

        for idx, item in enumerate(extracted, start=1):
            code = item.code.strip().upper()
            if code in seen_codes:
                code = f"REQ-{idx:03d}"
            seen_codes.add(code)

            evidence = item.source_evidence.strip() if item.source_evidence else None
            has_span, span = self.preprocessor.locate_evidence_span(
                evidence, raw_request, normalized_request
            )
            # If LLM cited translated English instead of original substring, retry matching original_text ONLY if it appears verbatim in raw_request
            orig_text = item.original_text.strip() if item.original_text else None
            if not has_span and orig_text and evidence and orig_text.lower() in raw_request.lower():
                # Never swap evidence silently if evidence doesn't match — flag it unless original_text matches verbatim
                pass

            status = item.status
            is_inferred = bool(item.is_inferred)
            flags: List[str] = []
            needs_review = False

            # Never allow AI assumptions or unsupported/translated-only items to pass as CONFIRMED
            if status == RequirementStatus.CONFIRMED and (is_inferred or not evidence or not has_span):
                status = RequirementStatus.MISSING if is_inferred else RequirementStatus.AMBIGUOUS
                flags.append("DOWNGRADED_UNVERIFIED_EVIDENCE")
                if not has_span and evidence:
                    flags.append("UNVERIFIED_SOURCE_SPAN")
                needs_review = True

            if status == RequirementStatus.MISSING:
                is_inferred = True
                if not evidence:
                    span = None

            orig_lang = (item.original_language or detected_language or "en").strip().lower()
            eng_interp = (item.english_interpretation or item.description).strip()
            preserved_original = orig_text or (evidence if evidence else None)

            req_dict: Dict[str, Any] = {
                "code": code,
                "title": item.title.strip(),
                "description": item.description.strip(),
                "category": item.category.value,
                "status": status.value,
                "human_review_status": "NEEDS_REVIEW" if needs_review else "PENDING",
                "confidence_score": round(float(item.confidence_score), 3),
                "source_evidence": evidence,
                "source_span": span,
                "classification_reason": item.classification_reason.strip(),
                "suggested_clarification": (
                    item.suggested_clarification.strip() if item.suggested_clarification else None
                ),
                "is_inferred": is_inferred,
                "needs_human_review": needs_review,
                "validation_flags": flags,
                "depends_on": [c.strip().upper() for c in item.depends_on_codes if c.strip()],
                "conflict_with": [c.strip().upper() for c in item.conflict_with_codes if c.strip()],
                "original_text": preserved_original,
                "original_language": orig_lang,
                "language_confidence": round(float(language_confidence), 3),
                "english_interpretation": eng_interp,
            }
            req_dict = self.ambiguity_detector.audit_requirement(req_dict)
            prepared.append(req_dict)

        return prepared
