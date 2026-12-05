from typing import Any, Dict, List, Optional

from app.models.schemas import (
    LLMProposalPayload,
    ProposalApprovalSection,
    ProposalApprovalStatus,
    ProposalContent,
)
from app.services.ai.base import LLMProvider, load_prompt, wrap_untrusted_input

TBC = "To be confirmed"


class ProposalGenerationService:
    """Converts an approved/latest brief and scope into a 15-section editable proposal without inventing costs or dates."""

    def generate_proposal(
        self,
        project: Dict[str, Any],
        requirements: List[Dict[str, Any]],
        latest_brief: Optional[Dict[str, Any]],
        latest_scope: Optional[Dict[str, Any]],
        client_name: Optional[str] = None,
        estimated_cost: Optional[str] = None,
        timeline_input: Optional[str] = None,
        llm: Optional[LLMProvider] = None,
    ) -> ProposalContent:
        resolved_client = (client_name or "").strip() or TBC
        resolved_cost = (estimated_cost or "").strip() or TBC
        resolved_timeline = self._resolve_timeline(timeline_input, requirements)

        scope_content = (latest_scope or {}).get("content") or {}
        brief_content = (latest_brief or {}).get("content") or {}
        scope_status = (latest_scope or {}).get("approval_status") or "UNAPPROVED"

        optional_features = self._build_optional_features(scope_content)
        excluded_features = self._build_excluded_features(scope_content)
        included_features = list(scope_content.get("included_features") or []) or list(
            brief_content.get("confirmed_scope") or []
        )
        deliverables = list(scope_content.get("agreed_deliverables") or []) or list(
            brief_content.get("deliverables") or []
        )

        if llm is not None:
            try:
                llm_prop = self._generate_with_llm(
                    llm,
                    project,
                    brief_content,
                    scope_content,
                    resolved_client,
                    resolved_cost,
                    resolved_timeline,
                    optional_features,
                    excluded_features,
                )
                return self._apply_deterministic_guards(
                    llm_prop,
                    project,
                    brief_content,
                    included_features,
                    excluded_features,
                    optional_features,
                    deliverables,
                    resolved_client,
                    resolved_cost,
                    resolved_timeline,
                    scope_status,
                )
            except Exception:
                pass

        return self._assemble_deterministic(
            project,
            brief_content,
            included_features,
            excluded_features,
            optional_features,
            deliverables,
            resolved_client,
            resolved_cost,
            resolved_timeline,
            scope_status,
        )

    @staticmethod
    def _resolve_timeline(
        timeline_input: Optional[str], requirements: List[Dict[str, Any]]
    ) -> List[str]:
        if timeline_input and timeline_input.strip():
            lines = [
                line.strip()
                for line in timeline_input.replace(";", "\n").splitlines()
                if line.strip()
            ]
            if lines:
                return lines
        deadlines = [
            f"[{r['code']}] {r['title']}: {r['description']}"
            for r in requirements
            if r.get("status") == "CONFIRMED"
            and r.get("category") == "DEADLINE"
            and r.get("human_review_status") != "REJECTED"
        ]
        return deadlines if deadlines else [TBC]

    @staticmethod
    def _build_optional_features(scope_content: Dict[str, Any]) -> List[str]:
        items: List[str] = []
        for s in scope_content.get("additional_requirements") or []:
            if isinstance(s, dict):
                title = s.get("title", "Suggested Feature")
                desc = s.get("description", "")
                impact = s.get("impact_note", "")
                items.append(
                    f"[Optional - Requires Separate Client Approval] {title}: {desc}"
                    + (f" ({impact})" if impact else "")
                )
        return items

    @staticmethod
    def _build_excluded_features(scope_content: Dict[str, Any]) -> List[str]:
        out: List[str] = []
        for item in scope_content.get("explicitly_excluded") or []:
            out.append(str(item))
        for item in scope_content.get("not_in_approved_scope") or []:
            out.append(str(item))
        return out

    def _generate_with_llm(
        self,
        llm: LLMProvider,
        project: Dict[str, Any],
        brief_content: Dict[str, Any],
        scope_content: Dict[str, Any],
        resolved_client: str,
        resolved_cost: str,
        resolved_timeline: List[str],
        optional_features: List[str],
        excluded_features: List[str],
    ) -> LLMProposalPayload:
        system_prompt = load_prompt("generate_proposal.txt")
        user_prompt = (
            f"Project Title: {project['title']}\n"
            f"User-Supplied Client Name: {resolved_client}\n"
            f"User-Supplied Estimated Cost: {resolved_cost}\n"
            f"User-Supplied/Confirmed Timeline: {resolved_timeline}\n\n"
            + wrap_untrusted_input("brief_summary", str(brief_content))
            + "\n\n"
            + wrap_untrusted_input("approved_scope", str(scope_content))
            + f"\n\nOPTIONAL FEATURES (MUST STAY MARKED OPTIONAL):\n{optional_features}"
            + f"\n\nEXCLUDED / OUT-OF-SCOPE ITEMS:\n{excluded_features}"
        )
        return llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=LLMProposalPayload,
        )

    @staticmethod
    def _apply_deterministic_guards(
        llm_prop: LLMProposalPayload,
        project: Dict[str, Any],
        brief_content: Dict[str, Any],
        included_features: List[str],
        excluded_features: List[str],
        optional_features: List[str],
        deliverables: List[str],
        resolved_client: str,
        resolved_cost: str,
        resolved_timeline: List[str],
        scope_status: str,
    ) -> ProposalContent:
        # Strict rule: never accept LLM-invented prices or timelines if user didn't supply them
        final_cost = resolved_cost if resolved_cost != TBC else TBC
        final_timeline = resolved_timeline if resolved_timeline != [TBC] else [TBC]

        guarded_optionals = [
            item
            if "[Optional" in item
            else f"[Optional - Requires Separate Client Approval] {item}"
            for item in (optional_features or llm_prop.optional_features)
        ]

        return ProposalContent(
            proposal_title=llm_prop.proposal_title or f"Project Proposal: {project['title']}",
            client_name=resolved_client,
            project_name=project["title"],
            project_overview=llm_prop.project_overview
            or brief_content.get("project_overview")
            or f"Project proposal for '{project['title']}'.",
            project_objectives=llm_prop.project_objectives
            or list(brief_content.get("project_objectives") or []),
            approved_project_scope=llm_prop.approved_project_scope or included_features,
            included_features=included_features or llm_prop.included_features,
            excluded_features=excluded_features or llm_prop.excluded_features,
            optional_features=guarded_optionals,
            deliverables=deliverables or llm_prop.deliverables,
            client_responsibilities=llm_prop.client_responsibilities
            or [
                "Provide timely feedback, domain assets, and clarification approvals.",
                "Review and sign off on deliverables per milestone.",
            ],
            developer_responsibilities=llm_prop.developer_responsibilities
            or [
                "Deliver the agreed features and deliverables within the approved project scope.",
                "Maintain code quality, security practices, and transparent milestone progress.",
            ],
            timeline_and_milestones=final_timeline,
            estimated_cost=final_cost,
            terms_and_conditions=llm_prop.terms_and_conditions
            or [
                "Work is strictly limited to the Approved Project Scope and Included Features listed above.",
                "Any Optional or Additional Requirements require a separate written change request and approval.",
                "Timeline and cost commitments apply only upon formal written approval by both parties.",
            ],
            approval_section=ProposalApprovalSection(
                approval_status=ProposalApprovalStatus.DRAFT,
                scope_approval_status=scope_status,
            ),
        )

    @staticmethod
    def _assemble_deterministic(
        project: Dict[str, Any],
        brief_content: Dict[str, Any],
        included_features: List[str],
        excluded_features: List[str],
        optional_features: List[str],
        deliverables: List[str],
        resolved_client: str,
        resolved_cost: str,
        resolved_timeline: List[str],
        scope_status: str,
    ) -> ProposalContent:
        return ProposalContent(
            proposal_title=f"Project Proposal: {project['title']}",
            client_name=resolved_client,
            project_name=project["title"],
            project_overview=brief_content.get("project_overview")
            or f"Structured project proposal for '{project['title']}' based on approved brief and scope.",
            project_objectives=list(brief_content.get("project_objectives") or [
                f"Deliver '{project['title']}' aligned with the approved scope."
            ]),
            approved_project_scope=included_features,
            included_features=included_features,
            excluded_features=excluded_features,
            optional_features=optional_features,
            deliverables=deliverables,
            client_responsibilities=[
                "Provide domain assets, timely review feedback, and written sign-off at each milestone.",
                "Approve any optional or additional change requests separately before implementation.",
            ],
            developer_responsibilities=[
                "Implement and validate all agreed included features and deliverables.",
                "Provide transparent progress updates and handover documentation.",
            ],
            timeline_and_milestones=resolved_timeline,
            estimated_cost=resolved_cost,
            terms_and_conditions=[
                "This proposal covers only the Approved Project Scope and Included Features.",
                "Features listed under Excluded Features or Optional Features are not part of the base commitment.",
                "Timeline and pricing marked 'To be confirmed' will be finalized via mutual written agreement.",
            ],
            approval_section=ProposalApprovalSection(
                approval_status=ProposalApprovalStatus.DRAFT,
                scope_approval_status=scope_status,
            ),
        )
