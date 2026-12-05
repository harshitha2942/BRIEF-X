from typing import Any, Dict, List, Optional

from app.models.schemas import BriefApprovalStatus, BriefContent, LLMBriefPayload
from app.services.ai.base import LLMProvider, load_prompt, wrap_untrusted_input


class BriefGenerationService:
    """Builds a structured 13-section project brief without converting unresolved gaps into confirmed scope."""

    def generate_brief(
        self,
        project: Dict[str, Any],
        requirements: List[Dict[str, Any]],
        questions: List[Dict[str, Any]],
        llm: Optional[LLMProvider] = None,
    ) -> BriefContent:
        confirmed = [r for r in requirements if r["status"] == "CONFIRMED"]
        unresolved_reqs = [r for r in requirements if r["status"] in ("MISSING", "AMBIGUOUS", "CONFLICTING")]
        open_questions = [q for q in questions if q.get("status") == "OPEN"]
        answered_questions = [
            q for q in questions if q.get("status") in ("ANSWERED", "RESOLVED") and q.get("user_answer")
        ]

        if llm is not None:
            try:
                llm_brief = self._generate_with_llm(
                    llm, project, confirmed, unresolved_reqs, answered_questions
                )
                return self._merge_with_deterministic_guards(
                    llm_brief, confirmed, unresolved_reqs, open_questions
                )
            except Exception:
                # Fall back to deterministic assembly from verified DB items rather than failing brief preview
                pass

        return self._assemble_deterministic(project, confirmed, unresolved_reqs, open_questions, answered_questions)

    def _generate_with_llm(
        self,
        llm: LLMProvider,
        project: Dict[str, Any],
        confirmed: List[Dict[str, Any]],
        unresolved_reqs: List[Dict[str, Any]],
        answered_questions: List[Dict[str, Any]],
    ) -> LLMBriefPayload:
        system_prompt = load_prompt("generate_brief.txt")
        confirmed_text = "\n".join(
            f"- [{r['code']}] ({r['category']}) {r['title']}: {r['description']}"
            for r in confirmed
        ) or "None confirmed yet."
        unresolved_text = "\n".join(
            f"- [{r['code']}] ({r['status']}) {r['title']}: {r['description']}"
            for r in unresolved_reqs
        ) or "None."
        answers_text = "\n".join(
            f"- Q: {q['question_text']} -> A: {q['user_answer']}"
            for q in answered_questions
        ) or "None."

        user_prompt = (
            f"Project Title: {project['title']}\n\n"
            + wrap_untrusted_input("client_request", project.get("normalized_request") or project["raw_request"])
            + f"\n\nCONFIRMED REQUIREMENTS:\n{confirmed_text}"
            + f"\n\nUNRESOLVED/ASSUMED ITEMS (DO NOT PUT IN CONFIRMED SCOPE):\n{unresolved_text}"
            + f"\n\nCLIENT CLARIFICATION ANSWERS:\n{answers_text}"
        )
        return llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=LLMBriefPayload,
        )

    @staticmethod
    def _merge_with_deterministic_guards(
        llm_brief: LLMBriefPayload,
        confirmed: List[Dict[str, Any]],
        unresolved_reqs: List[Dict[str, Any]],
        open_questions: List[Dict[str, Any]],
    ) -> BriefContent:
        unresolved_q_strings = [
            f"[{q.get('priority', 'MEDIUM')}] {q['question_text']}" for q in open_questions
        ]
        assumptions = list(llm_brief.assumptions_requiring_approval)
        for r in unresolved_reqs:
            entry = f"[{r['code']} - {r['status']}] {r['title']}: {r['description']}"
            if entry not in assumptions:
                assumptions.append(entry)

        return BriefContent(
            project_overview=llm_brief.project_overview,
            project_objectives=llm_brief.project_objectives,
            confirmed_scope=llm_brief.confirmed_scope
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed],
            functional_requirements=llm_brief.functional_requirements
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed if r["category"] == "FUNCTIONAL"],
            non_functional_requirements=llm_brief.non_functional_requirements
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed if r["category"] == "NON_FUNCTIONAL"],
            user_roles=llm_brief.user_roles
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed if r["category"] == "USER_ROLE"],
            deliverables=llm_brief.deliverables
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed if r["category"] == "DELIVERABLE"],
            constraints=llm_brief.constraints
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed if r["category"] in ("CONSTRAINT", "DEADLINE")],
            dependencies=llm_brief.dependencies
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed if r["category"] == "DEPENDENCY"],
            unresolved_questions=unresolved_q_strings,
            assumptions_requiring_approval=assumptions,
            acceptance_criteria=llm_brief.acceptance_criteria
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in confirmed if r["category"] == "ACCEPTANCE_CRITERIA"],
            approval_status=BriefApprovalStatus.DRAFT,
        )

    @staticmethod
    def _assemble_deterministic(
        project: Dict[str, Any],
        confirmed: List[Dict[str, Any]],
        unresolved_reqs: List[Dict[str, Any]],
        open_questions: List[Dict[str, Any]],
        answered_questions: List[Dict[str, Any]],
    ) -> BriefContent:
        def fmt(items: List[Dict[str, Any]]) -> List[str]:
            return [f"[{r['code']}] {r['title']}: {r['description']}" for r in items]

        objectives = [
            f"Deliver '{project['title']}' aligned with verified client requirements.",
        ]
        if answered_questions:
            objectives.append(
                f"Incorporate {len(answered_questions)} client clarification decision(s) into verified scope."
            )

        return BriefContent(
            project_overview=(
                f"Structured project brief for '{project['title']}'. "
                f"Derived from source request analysis with {len(confirmed)} confirmed requirement(s) "
                f"and {len(unresolved_reqs)} unresolved/clarification item(s)."
            ),
            project_objectives=objectives,
            confirmed_scope=fmt(confirmed),
            functional_requirements=fmt([r for r in confirmed if r["category"] == "FUNCTIONAL"]),
            non_functional_requirements=fmt([r for r in confirmed if r["category"] == "NON_FUNCTIONAL"]),
            user_roles=fmt([r for r in confirmed if r["category"] == "USER_ROLE"]),
            deliverables=fmt([r for r in confirmed if r["category"] == "DELIVERABLE"]),
            constraints=fmt([r for r in confirmed if r["category"] in ("CONSTRAINT", "DEADLINE")]),
            dependencies=fmt([r for r in confirmed if r["category"] == "DEPENDENCY"]),
            unresolved_questions=[
                f"[{q.get('priority', 'MEDIUM')}] {q['question_text']}" for q in open_questions
            ],
            assumptions_requiring_approval=[
                f"[{r['code']} - {r['status']}] {r['title']}: {r['description']}"
                for r in unresolved_reqs
            ],
            acceptance_criteria=fmt([r for r in confirmed if r["category"] == "ACCEPTANCE_CRITERIA"]),
            approval_status=BriefApprovalStatus.DRAFT,
        )
