from typing import Any, Dict, List

from app.models.schemas import LLMClarificationQuestion, QuestionPriority
from app.services.semantic_similarity_service import SemanticSimilarityService

PRIORITY_ORDER = {
    QuestionPriority.CRITICAL.value: 0,
    QuestionPriority.HIGH.value: 1,
    QuestionPriority.MEDIUM.value: 2,
    QuestionPriority.LOW.value: 3,
}


class QuestionGenerationService:
    """Deduplicates, prioritizes, and ensures complete coverage of clarification questions."""

    def __init__(self, similarity_service: SemanticSimilarityService | None = None) -> None:
        self.similarity = similarity_service or SemanticSimilarityService()

    def build_questions(
        self,
        llm_questions: List[LLMClarificationQuestion],
        persisted_requirements: List[Dict[str, Any]],
        preferred_language: str = "en",
    ) -> List[Dict[str, Any]]:
        req_by_code = {r["code"]: r for r in persisted_requirements}
        candidates: List[Dict[str, Any]] = []

        for q in llm_questions:
            code = q.related_requirement_code.strip().upper() if q.related_requirement_code else None
            linked = req_by_code.get(code) if code else None
            q_lang = (q.preferred_language or preferred_language or "en").strip().lower()
            candidates.append(
                {
                    "requirement_id": linked["id"] if linked else None,
                    "related_requirement_code": code,
                    "question_text": q.question_text.strip(),
                    "question_text_en": (q.question_text_en.strip() if q.question_text_en else q.question_text.strip()),
                    "preferred_language": q_lang,
                    "priority": q.priority.value,
                    "impact_dimensions": q.impact_dimensions or ["scope"],
                    "explanation": q.explanation.strip(),
                    "suggested_options": [o.strip() for o in q.suggested_options if o.strip()],
                    "status": "OPEN",
                }
            )

        # Ensure every MISSING / AMBIGUOUS / CONFLICTING requirement has at least one question
        covered_codes = {
            c["related_requirement_code"] for c in candidates if c.get("related_requirement_code")
        }
        for req in persisted_requirements:
            if req["status"] in ("MISSING", "AMBIGUOUS", "CONFLICTING") and req["code"] not in covered_codes:
                priority = "CRITICAL" if req["status"] == "CONFLICTING" else "HIGH"
                question_text = (
                    req.get("suggested_clarification")
                    or f"Please clarify the expected behavior and scope for '{req['title']}'."
                )
                candidates.append(
                    {
                        "requirement_id": req["id"],
                        "related_requirement_code": req["code"],
                        "question_text": question_text,
                        "question_text_en": question_text,
                        "preferred_language": req.get("original_language") or preferred_language or "en",
                        "priority": priority,
                        "impact_dimensions": ["scope", "delivery"],
                        "explanation": req.get("classification_reason")
                        or "Requirement was flagged as incomplete or ambiguous during analysis.",
                        "suggested_options": [],
                        "status": "OPEN",
                    }
                )

        # Deduplicate semantically near-identical questions
        deduped = self._deduplicate_questions(candidates)
        deduped.sort(key=lambda item: PRIORITY_ORDER.get(item["priority"], 99))
        return deduped

    def _deduplicate_questions(self, questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if len(questions) <= 1:
            return questions
        texts = [q["question_text"] for q in questions]
        similar_pairs = self.similarity.find_similar_pairs(texts, threshold=0.86)
        drop_indices: set[int] = set()
        for i, j, _ in similar_pairs:
            # Keep the higher-priority question (lower PRIORITY_ORDER value)
            pi = PRIORITY_ORDER.get(questions[i]["priority"], 99)
            pj = PRIORITY_ORDER.get(questions[j]["priority"], 99)
            if pi <= pj:
                drop_indices.add(j)
            else:
                drop_indices.add(i)
        return [q for idx, q in enumerate(questions) if idx not in drop_indices]
