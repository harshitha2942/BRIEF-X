from typing import Any, Dict, List, Optional

from app.models.schemas import (
    AdditionalRequirementSuggestion,
    LLMScopePayload,
    ScopeContent,
)
from app.services.ai.base import LLMProvider, load_prompt, wrap_untrusted_input


class ScopeGenerationService:
    """Converts approved/confirmed project requirements into a 3-part editable scope with deterministic warnings."""

    def generate_scope(
        self,
        project: Dict[str, Any],
        requirements: List[Dict[str, Any]],
        questions: List[Dict[str, Any]],
        latest_brief: Optional[Dict[str, Any]] = None,
        llm: Optional[LLMProvider] = None,
    ) -> ScopeContent:
        confirmed_reqs = [
            r
            for r in requirements
            if r.get("status") == "CONFIRMED" and r.get("human_review_status") != "REJECTED"
        ]
        approved_reqs = [
            r for r in confirmed_reqs if r.get("human_review_status") == "APPROVED"
        ]
        # Prefer explicitly human-approved items first, otherwise all confirmed non-rejected items
        included_source = approved_reqs if approved_reqs else confirmed_reqs

        explicitly_rejected = [
            r for r in requirements if r.get("human_review_status") == "REJECTED"
        ]
        unconfirmed_reqs = [
            r
            for r in requirements
            if r.get("status") in ("MISSING", "AMBIGUOUS", "CONFLICTING")
            and r.get("human_review_status") != "REJECTED"
        ]
        # If approved_reqs exist, confirmed-but-unapproved items also stay noted as not yet in approved scope
        pending_confirmed = (
            [r for r in confirmed_reqs if r.get("human_review_status") != "APPROVED"]
            if approved_reqs
            else []
        )

        warnings = self.build_unresolved_warnings(requirements, questions, approved_reqs)

        if llm is not None:
            try:
                llm_scope = self._generate_with_llm(
                    llm,
                    project,
                    included_source,
                    explicitly_rejected,
                    unconfirmed_reqs + pending_confirmed,
                    latest_brief,
                )
                return self._apply_deterministic_guards(
                    llm_scope,
                    included_source,
                    explicitly_rejected,
                    unconfirmed_reqs + pending_confirmed,
                    warnings,
                )
            except Exception:
                pass

        return self._assemble_deterministic(
            project,
            included_source,
            explicitly_rejected,
            unconfirmed_reqs + pending_confirmed,
            warnings,
        )

    @staticmethod
    def build_unresolved_warnings(
        requirements: List[Dict[str, Any]],
        questions: List[Dict[str, Any]],
        approved_reqs: List[Dict[str, Any]],
    ) -> List[str]:
        warnings: List[str] = []
        missing_count = sum(1 for r in requirements if r.get("status") == "MISSING")
        ambiguous_count = sum(1 for r in requirements if r.get("status") == "AMBIGUOUS")
        conflicting_count = sum(1 for r in requirements if r.get("status") == "CONFLICTING")
        open_qs = [q for q in questions if q.get("status") == "OPEN"]
        critical_open = [q for q in open_qs if q.get("priority") in ("CRITICAL", "HIGH")]

        if not requirements:
            warnings.append("No extracted requirements exist yet. Run AI analysis before finalizing scope.")
        if missing_count:
            warnings.append(f"{missing_count} requirement(s) are still classified as MISSING.")
        if ambiguous_count:
            warnings.append(f"{ambiguous_count} requirement(s) are still classified as AMBIGUOUS.")
        if conflicting_count:
            warnings.append(f"{conflicting_count} requirement(s) have unresolved CONFLICTING status.")
        if critical_open:
            warnings.append(
                f"{len(critical_open)} CRITICAL/HIGH priority clarification question(s) remain unanswered."
            )
        elif open_qs:
            warnings.append(f"{len(open_qs)} clarification question(s) remain open.")
        if requirements and not approved_reqs:
            warnings.append(
                "No requirements have explicit human 'APPROVED' review status yet; scope uses confirmed non-rejected requirements."
            )
        return warnings

    def _generate_with_llm(
        self,
        llm: LLMProvider,
        project: Dict[str, Any],
        included_source: List[Dict[str, Any]],
        explicitly_rejected: List[Dict[str, Any]],
        not_in_scope: List[Dict[str, Any]],
        latest_brief: Optional[Dict[str, Any]],
    ) -> LLMScopePayload:
        system_prompt = load_prompt("generate_scope.txt")
        inc_txt = "\n".join(
            f"- [{r['code']}] ({r['category']}) {r['title']}: {r['description']}"
            for r in included_source
        ) or "None."
        rej_txt = "\n".join(
            f"- [{r['code']}] {r['title']}: {r['description']}"
            for r in explicitly_rejected
        ) or "None explicitly excluded."
        unconf_txt = "\n".join(
            f"- [{r['code']}] ({r['status']}) {r['title']}: {r['description']}"
            for r in not_in_scope
        ) or "None."
        brief_txt = ""
        if latest_brief and isinstance(latest_brief.get("content"), dict):
            bc = latest_brief["content"]
            brief_txt = f"\n\nAPPROVED/LATEST BRIEF DELIVERABLES: {bc.get('deliverables', [])}"

        user_prompt = (
            f"Project Title: {project['title']}\n\n"
            + wrap_untrusted_input("client_request", project.get("normalized_request") or project["raw_request"])
            + f"\n\nAPPROVED/CONFIRMED REQUIREMENTS:\n{inc_txt}"
            + f"\n\nEXPLICITLY REJECTED/EXCLUDED BY CLIENT:\n{rej_txt}"
            + f"\n\nUNCONFIRMED / NOT IN APPROVED SCOPE:\n{unconf_txt}"
            + brief_txt
        )
        return llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=LLMScopePayload,
        )

    @staticmethod
    def _apply_deterministic_guards(
        llm_scope: LLMScopePayload,
        included_source: List[Dict[str, Any]],
        explicitly_rejected: List[Dict[str, Any]],
        not_in_scope: List[Dict[str, Any]],
        warnings: List[str],
    ) -> ScopeContent:
        explicit_items = list(llm_scope.explicitly_excluded)
        for r in explicitly_rejected:
            entry = f"[Explicitly Excluded - {r['code']}] {r['title']}: {r['description']}"
            if not any(r["code"] in item for item in explicit_items):
                explicit_items.append(entry)

        not_mentioned_items = list(llm_scope.not_in_approved_scope)
        for r in not_in_scope:
            entry = f"[Not in Approved Scope ({r['status']}) - {r['code']}] {r['title']}: {r['description']}"
            if not any(r["code"] in item for item in not_mentioned_items):
                not_mentioned_items.append(entry)

        suggestions = [
            AdditionalRequirementSuggestion(
                title=s.title,
                description=s.description,
                impact_note=s.impact_note,
                requires_separate_approval=True,
                ai_suggested=True,
            )
            for s in llm_scope.additional_requirements
        ]

        return ScopeContent(
            scope_summary=llm_scope.scope_summary,
            included_features=llm_scope.included_features
            or [f"[{r['code']}] {r['title']}: {r['description']}" for r in included_source],
            included_functionalities=llm_scope.included_functionalities
            or [
                f"[{r['code']}] {r['title']}: {r['description']}"
                for r in included_source
                if r.get("category") in ("FUNCTIONAL", "NON_FUNCTIONAL")
            ],
            agreed_deliverables=llm_scope.agreed_deliverables
            or [
                f"[{r['code']}] {r['title']}: {r['description']}"
                for r in included_source
                if r.get("category") == "DELIVERABLE"
            ],
            explicitly_excluded=explicit_items,
            not_in_approved_scope=not_mentioned_items,
            additional_requirements=suggestions,
            unresolved_warnings=warnings,
        )

    @staticmethod
    def _assemble_deterministic(
        project: Dict[str, Any],
        included_source: List[Dict[str, Any]],
        explicitly_rejected: List[Dict[str, Any]],
        not_in_scope: List[Dict[str, Any]],
        warnings: List[str],
    ) -> ScopeContent:
        def fmt(items: List[Dict[str, Any]]) -> List[str]:
            return [f"[{r['code']}] {r['title']}: {r['description']}" for r in items]

        return ScopeContent(
            scope_summary=(
                f"Structured scope for '{project['title']}' derived from "
                f"{len(included_source)} approved/confirmed requirement(s)."
            ),
            included_features=fmt(included_source),
            included_functionalities=fmt(
                [r for r in included_source if r.get("category") in ("FUNCTIONAL", "NON_FUNCTIONAL")]
            ),
            agreed_deliverables=fmt([r for r in included_source if r.get("category") == "DELIVERABLE"]),
            explicitly_excluded=[
                f"[Explicitly Excluded - {r['code']}] {r['title']}: {r['description']}"
                for r in explicitly_rejected
            ],
            not_in_approved_scope=[
                f"[Not in Approved Scope ({r['status']}) - {r['code']}] {r['title']}: {r['description']}"
                for r in not_in_scope
            ],
            additional_requirements=[],
            unresolved_warnings=warnings,
        )
