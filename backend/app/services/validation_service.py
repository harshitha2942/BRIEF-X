from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from app.core.config import get_settings
from app.models.schemas import (
    CompletenessBreakdown,
    RequirementStatus,
    ValidationFinding,
    ValidationResultOut,
)
from app.services.contradiction_detection_service import ContradictionDetectionService
from app.services.preprocessing_service import PreprocessingService
from app.services.semantic_similarity_service import SemanticSimilarityService


class ValidationService:
    """Deterministic validation engine separate from LLM reasoning."""

    def __init__(
        self,
        preprocessor: PreprocessingService | None = None,
        similarity: SemanticSimilarityService | None = None,
        contradiction_detector: ContradictionDetectionService | None = None,
    ) -> None:
        self.preprocessor = preprocessor or PreprocessingService()
        self.similarity = similarity or SemanticSimilarityService()
        self.contradiction_detector = contradiction_detector or ContradictionDetectionService()

    def validate_project(
        self,
        project: Dict[str, Any],
        requirements: List[Dict[str, Any]],
        questions: List[Dict[str, Any]],
        from_client_portal: bool = False,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], ValidationResultOut]:
        """
        Runs deterministic checks across requirements and clarification answers.
        Returns (updated_requirements, updated_questions, ValidationResultOut).
        """
        settings = get_settings()
        findings: List[ValidationFinding] = []
        raw_text = project.get("raw_request") or ""
        norm_text = project.get("normalized_request") or ""

        # Index answered questions by requirement_id and code
        answered_by_req_id: Dict[str, List[Dict[str, Any]]] = {}
        answered_by_code: Dict[str, List[Dict[str, Any]]] = {}
        updated_questions: List[Dict[str, Any]] = []

        for q in questions:
            q_copy = dict(q)
            if q_copy.get("status") == "ANSWERED" and (q_copy.get("user_answer") or "").strip():
                if q_copy.get("requirement_id"):
                    answered_by_req_id.setdefault(q_copy["requirement_id"], []).append(q_copy)
                if q_copy.get("related_requirement_code"):
                    answered_by_code.setdefault(q_copy["related_requirement_code"], []).append(q_copy)
            updated_questions.append(q_copy)

        updated_reqs: List[Dict[str, Any]] = []
        changed_count = 0

        for req in requirements:
            r = dict(req)
            flags = [f for f in (r.get("validation_flags") or []) if not f.startswith("POTENTIAL_DUPLICATE")]
            original_status = r["status"]

            # 1. Apply verified client clarification answers to update status deterministically
            linked_answers = (
                answered_by_req_id.get(r["id"], [])
                or answered_by_code.get(r["code"], [])
            )
            if linked_answers and r["status"] in ("MISSING", "AMBIGUOUS", "CONFLICTING"):
                answer_texts = [a["user_answer"].strip() for a in linked_answers if a.get("user_answer")]
                if answer_texts:
                    # Preserve original client evidence text before linking clarification evidence
                    if not r.get("original_text") and r.get("source_evidence"):
                        r["original_text"] = r["source_evidence"]
                    clarification_evidence = "Client Clarification: " + " | ".join(answer_texts)
                    r["source_evidence"] = clarification_evidence
                    r["description"] = f"{r['description']} [Clarified: {'; '.join(answer_texts)}]"
                    r["status"] = RequirementStatus.CONFIRMED.value
                    r["is_inferred"] = False
                    r["classification_reason"] = (
                        f"Confirmed via client clarification response ({len(answer_texts)} answer(s))."
                    )
                    r["confidence_score"] = max(float(r["confidence_score"]), 0.90)
                    if from_client_portal:
                        r["needs_human_review"] = True
                        r["human_review_status"] = "NEEDS_REVIEW"
                        if "CLIENT_CLARIFIED_NEEDS_REVIEW" not in flags:
                            flags.append("CLIENT_CLARIFIED_NEEDS_REVIEW")
                    else:
                        r["needs_human_review"] = False
                    if "DOWNGRADED_UNVERIFIED_EVIDENCE" in flags:
                        flags.remove("DOWNGRADED_UNVERIFIED_EVIDENCE")
                    for a in linked_answers:
                        a["status"] = "RESOLVED"
                    findings.append(
                        ValidationFinding(
                            severity="INFO",
                            rule="CLARIFICATION_APPLIED",
                            message=f"{r['code']} updated from {original_status} to CONFIRMED using client answer.",
                            requirement_id=r["id"],
                            requirement_code=r["code"],
                        )
                    )

            # 2. Missing-field checks
            for field_name in ("title", "description", "category", "classification_reason"):
                if not str(r.get(field_name) or "").strip():
                    flags.append(f"MISSING_FIELD:{field_name}")
                    r["needs_human_review"] = True
                    findings.append(
                        ValidationFinding(
                            severity="ERROR",
                            rule="MISSING_REQUIRED_FIELD",
                            message=f"{r['code']} is missing required field '{field_name}'.",
                            requirement_id=r["id"],
                            requirement_code=r["code"],
                        )
                    )

            # 3. Evidence verification for CONFIRMED requirements
            evidence = (r.get("source_evidence") or "").strip()
            is_clarification_backed = evidence.startswith("Client Clarification:")
            is_human_approved = r.get("human_review_status") == "APPROVED"

            if r["status"] == RequirementStatus.CONFIRMED.value and not is_clarification_backed and not is_human_approved:
                has_span, span = self.preprocessor.locate_evidence_span(evidence, raw_text, norm_text)
                if r.get("is_inferred") or not evidence or not has_span:
                    r["status"] = (
                        RequirementStatus.MISSING.value
                        if r.get("is_inferred")
                        else RequirementStatus.AMBIGUOUS.value
                    )
                    r["needs_human_review"] = True
                    if "MISSING_EVIDENCE" not in flags:
                        flags.append("MISSING_EVIDENCE")
                    findings.append(
                        ValidationFinding(
                            severity="WARNING",
                            rule="EVIDENCE_VERIFICATION",
                            message=f"{r['code']} could not be verified against source text and was downgraded from CONFIRMED to {r['status']}.",
                            requirement_id=r["id"],
                            requirement_code=r["code"],
                        )
                    )
                else:
                    r["source_span"] = span

            # 4. Confidence threshold check
            if float(r.get("confidence_score", 0.0)) < settings.confidence_review_threshold:
                if "LOW_CONFIDENCE" not in flags:
                    flags.append("LOW_CONFIDENCE")
                if r.get("human_review_status") != "APPROVED":
                    r["needs_human_review"] = True
                findings.append(
                    ValidationFinding(
                        severity="WARNING",
                        rule="CONFIDENCE_THRESHOLD",
                        message=f"{r['code']} confidence ({r['confidence_score']:.2f}) is below threshold ({settings.confidence_review_threshold:.2f}); flagged for human review.",
                        requirement_id=r["id"],
                        requirement_code=r["code"],
                    )
                )

            r["validation_flags"] = sorted(set(flags))
            if r["status"] != original_status or r["validation_flags"] != (req.get("validation_flags") or []):
                changed_count += 1
            updated_reqs.append(r)

        # 5. Duplicate requirement checks (semantic similarity)
        if len(updated_reqs) > 1:
            texts = [f"{r['title']}. {r['description']}" for r in updated_reqs]
            dup_pairs = self.similarity.find_similar_pairs(
                texts, threshold=settings.duplicate_similarity_threshold
            )
            for i, j, sim_score in dup_pairs:
                code_i = updated_reqs[i]["code"]
                code_j = updated_reqs[j]["code"]
                updated_reqs[i]["validation_flags"] = sorted(
                    set(updated_reqs[i]["validation_flags"] + [f"POTENTIAL_DUPLICATE:{code_j}"])
                )
                updated_reqs[j]["validation_flags"] = sorted(
                    set(updated_reqs[j]["validation_flags"] + [f"POTENTIAL_DUPLICATE:{code_i}"])
                )
                updated_reqs[i]["needs_human_review"] = True
                updated_reqs[j]["needs_human_review"] = True
                findings.append(
                    ValidationFinding(
                        severity="WARNING",
                        rule="DUPLICATE_CHECK",
                        message=f"Potential duplicate requirements detected: {code_i} and {code_j} (similarity {sim_score:.2f}).",
                        requirement_id=updated_reqs[j]["id"],
                        requirement_code=code_j,
                    )
                )

        # 6. Dependency checks
        codes_present = {r["code"]: r for r in updated_reqs}
        for r in updated_reqs:
            for dep_code in r.get("depends_on") or []:
                if dep_code not in codes_present:
                    if "BROKEN_DEPENDENCY" not in r["validation_flags"]:
                        r["validation_flags"].append("BROKEN_DEPENDENCY")
                    findings.append(
                        ValidationFinding(
                            severity="WARNING",
                            rule="DEPENDENCY_CHECK",
                            message=f"{r['code']} references unknown dependency {dep_code}.",
                            requirement_id=r["id"],
                            requirement_code=r["code"],
                        )
                    )
                elif (
                    r["status"] == RequirementStatus.CONFIRMED.value
                    and codes_present[dep_code]["status"] in ("MISSING", "CONFLICTING")
                ):
                    if "UNRESOLVED_DEPENDENCY" not in r["validation_flags"]:
                        r["validation_flags"].append("UNRESOLVED_DEPENDENCY")
                    r["needs_human_review"] = True
                    findings.append(
                        ValidationFinding(
                            severity="WARNING",
                            rule="DEPENDENCY_CHECK",
                            message=f"Confirmed {r['code']} depends on unresolved requirement {dep_code} ({codes_present[dep_code]['status']}).",
                            requirement_id=r["id"],
                            requirement_code=r["code"],
                        )
                    )

        # 7. Deterministic basic contradiction check
        det_conflicts = self.contradiction_detector.detect_deterministic_conflicts(raw_text, updated_reqs)
        for conflict in det_conflicts:
            ca = codes_present.get(conflict["code_a"])
            cb = codes_present.get(conflict["code_b"])
            if ca and cb and ca["status"] == "CONFIRMED" and cb["status"] == "CONFIRMED":
                # Flag for review without making absolute false claims when reconcilable
                ca["needs_human_review"] = True
                cb["needs_human_review"] = True
                if "POTENTIAL_CONFLICT" not in ca["validation_flags"]:
                    ca["validation_flags"].append("POTENTIAL_CONFLICT")
                if "POTENTIAL_CONFLICT" not in cb["validation_flags"]:
                    cb["validation_flags"].append("POTENTIAL_CONFLICT")
            findings.append(
                ValidationFinding(
                    severity="WARNING",
                    rule="CONTRADICTION_CHECK",
                    message=f"Potential conflict between {conflict['code_a']} and {conflict['code_b']}: {conflict['explanation']}",
                    requirement_code=conflict["code_a"],
                )
            )

        completeness = self.calculate_completeness(updated_reqs, updated_questions)
        passed = not any(f.severity == "ERROR" for f in findings)

        result = ValidationResultOut(
            project_id=project["id"],
            passed=passed,
            findings=findings,
            updated_requirements_count=changed_count,
            completeness=completeness,
            validated_at=datetime.now(timezone.utc),
        )
        return updated_reqs, updated_questions, result

    @staticmethod
    def calculate_completeness(
        requirements: List[Dict[str, Any]],
        questions: List[Dict[str, Any]],
    ) -> CompletenessBreakdown:
        total = len(requirements)
        confirmed = sum(1 for r in requirements if r["status"] == "CONFIRMED")
        missing = sum(1 for r in requirements if r["status"] == "MISSING")
        ambiguous = sum(1 for r in requirements if r["status"] == "AMBIGUOUS")
        conflicting = sum(1 for r in requirements if r["status"] == "CONFLICTING")
        needs_review = sum(
            1
            for r in requirements
            if r.get("needs_human_review") and r.get("human_review_status") != "APPROVED"
        )

        open_questions = [q for q in questions if q.get("status") == "OPEN"]
        answered_questions = [q for q in questions if q.get("status") in ("ANSWERED", "RESOLVED")]
        open_critical_high = sum(
            1 for q in open_questions if q.get("priority") in ("CRITICAL", "HIGH")
        )

        if total == 0:
            return CompletenessBreakdown(
                score=0.0,
                total_requirements=0,
                confirmed_count=0,
                missing_count=0,
                ambiguous_count=0,
                conflicting_count=0,
                needs_review_count=0,
                open_questions_count=len(open_questions),
                answered_questions_count=len(answered_questions),
                formula_description="No requirements extracted yet (0%).",
                penalties={},
            )

        weighted_sum = (confirmed * 1.0) + (ambiguous * 0.45) + (conflicting * 0.15) + (missing * 0.0)
        base_score = (weighted_sum / total) * 100.0

        question_penalty = min(15.0, open_critical_high * 3.0)
        review_penalty = min(10.0, needs_review * 2.0)
        final_score = round(max(0.0, min(100.0, base_score - question_penalty - review_penalty)), 1)

        formula_desc = (
            "Weighted Requirement Coverage "
            "(CONFIRMED=1.0, AMBIGUOUS=0.45, CONFLICTING=0.15, MISSING=0.0) "
            "minus penalties for open CRITICAL/HIGH questions (-3 pts each, max -15) "
            "and unapproved review flags (-2 pts each, max -10)."
        )

        return CompletenessBreakdown(
            score=final_score,
            total_requirements=total,
            confirmed_count=confirmed,
            missing_count=missing,
            ambiguous_count=ambiguous,
            conflicting_count=conflicting,
            needs_review_count=needs_review,
            open_questions_count=len(open_questions),
            answered_questions_count=len(answered_questions),
            formula_description=formula_desc,
            penalties={
                "base_coverage_score": round(base_score, 1),
                "open_high_priority_questions_penalty": round(question_penalty, 1),
                "pending_human_review_penalty": round(review_penalty, 1),
            },
        )
