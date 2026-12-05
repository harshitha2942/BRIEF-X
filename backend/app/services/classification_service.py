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

            status = item.status
            is_inferred = bool(item.is_inferred)
            flags: List[str] = []
            needs_review = False

            # Never allow AI assumptions or unsupported items to pass as CONFIRMED
            if status == RequirementStatus.CONFIRMED and (is_inferred or not evidence or not has_span):
                status = RequirementStatus.MISSING if is_inferred else RequirementStatus.AMBIGUOUS
                flags.append("DOWNGRADED_UNVERIFIED_EVIDENCE")
                needs_review = True

            if status == RequirementStatus.MISSING:
                is_inferred = True
                if not evidence:
                    span = None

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
            }
            req_dict = self.ambiguity_detector.audit_requirement(req_dict)
            prepared.append(req_dict)

        return prepared
