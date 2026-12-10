import re
from typing import Any, Dict, List, Optional, Set

from app.models.schemas import ChangeImpactItem, ChangeImpactSummary
from app.services.ai.base import LLMProvider
from app.services.preprocessing_service import PreprocessingService
from app.services.requirement_extraction_service import RequirementExtractionService

_CATEGORY_TO_BRIEF = {
    "FUNCTIONAL": ["4. Functional Requirements", "3. Confirmed Scope"],
    "NON_FUNCTIONAL": ["5. Non-Functional Requirements"],
    "ENTITY": ["4. Functional Requirements", "9. Dependencies"],
    "CONSTRAINT": ["8. Constraints", "3. Confirmed Scope"],
    "DELIVERABLE": ["7. Deliverables", "3. Confirmed Scope"],
    "USER_ROLE": ["6. User Roles", "4. Functional Requirements"],
    "DEPENDENCY": ["9. Dependencies"],
    "DEADLINE": ["8. Constraints", "12. Acceptance Criteria"],
    "ACCEPTANCE_CRITERIA": ["12. Acceptance Criteria"],
}

_CATEGORY_TO_SCOPE = {
    "FUNCTIONAL": ["Included Features", "Included Functionalities"],
    "NON_FUNCTIONAL": ["Included Functionalities"],
    "DELIVERABLE": ["Agreed Deliverables"],
    "CONSTRAINT": ["Excluded / Constraints"],
    "USER_ROLE": ["Included Functionalities"],
    "DEPENDENCY": ["Included Functionalities", "Additional Requirements"],
    "DEADLINE": ["Agreed Deliverables"],
    "ENTITY": ["Included Features"],
    "ACCEPTANCE_CRITERIA": ["Agreed Deliverables"],
}


def _extract_numeric_quantities(text: str) -> List[str]:
    word_nums = {
        "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
        "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
        "fifteen": "15", "twenty": "20", "thirty": "30",
    }
    lowered = text.lower()
    for word, digit in word_nums.items():
        lowered = re.sub(rf"\b{word}\b", digit, lowered)
    return re.findall(r"\b\d+\s+[a-z]+\b", lowered)


class ChangeImpactService:
    """Dependency-aware change impact analysis across requirements, brief, scope, and proposal."""

    def __init__(self, preprocessor: PreprocessingService | None = None) -> None:
        self.preprocessor = preprocessor or PreprocessingService()

    def analyze_impact(
        self,
        project: Dict[str, Any],
        current_requirements: List[Dict[str, Any]],
        updated_request: str,
        llm: Optional[LLMProvider] = None,
    ) -> ChangeImpactSummary:
        baseline_text = project.get("raw_request") or ""
        baseline_clauses = [s.text for s in self.preprocessor.split_sentences(baseline_text)]
        updated_clauses = [s.text for s in self.preprocessor.split_sentences(updated_request)]

        req_by_code = {r["code"]: r for r in current_requirements if r.get("code")}
        items: List[ChangeImpactItem] = []

        # Attempt structured comparison with LLM if key available; otherwise deterministic comparison
        extracted_new: Optional[List[Dict[str, Any]]] = None
        if llm is not None:
            try:
                extractor = RequirementExtractionService(self.preprocessor)
                _, payload = extractor.extract_and_classify(llm, updated_request)
                extracted_new = [
                    {
                        "code": r.code.strip().upper(),
                        "title": r.title.strip(),
                        "description": r.description.strip(),
                        "category": r.category.value,
                        "depends_on": [c.strip().upper() for c in r.depends_on_codes],
                    }
                    for r in payload.requirements
                ]
            except Exception:
                extracted_new = None

        if extracted_new is not None:
            new_by_title = {r["title"].lower(): r for r in extracted_new}
            old_by_title = {r["title"].lower(): r for r in current_requirements}

            # 1. Detect modified or unchanged by matching title / code
            for old_r in current_requirements:
                match = new_by_title.get(old_r["title"].lower()) or next(
                    (n for n in extracted_new if n["code"] == old_r["code"]), None
                )
                if not match:
                    items.append(
                        self._make_item(
                            code=old_r["code"],
                            title=old_r["title"],
                            category=old_r.get("category", "FUNCTIONAL"),
                            change_type="REMOVED",
                            orig=f"{old_r['title']}: {old_r['description']}",
                            upd=None,
                            req_by_code=req_by_code,
                        )
                    )
                elif match["description"].strip() != old_r["description"].strip() or match["title"].strip() != old_r["title"].strip():
                    items.append(
                        self._make_item(
                            code=old_r["code"],
                            title=match["title"],
                            category=match.get("category", old_r.get("category", "FUNCTIONAL")),
                            change_type="MODIFIED",
                            orig=f"{old_r['title']}: {old_r['description']}",
                            upd=f"{match['title']}: {match['description']}",
                            req_by_code=req_by_code,
                        )
                    )

            for new_r in extracted_new:
                if new_r["title"].lower() not in old_by_title and new_r["code"] not in req_by_code:
                    items.append(
                        self._make_item(
                            code=new_r["code"],
                            title=new_r["title"],
                            category=new_r.get("category", "FUNCTIONAL"),
                            change_type="ADDED",
                            orig=None,
                            upd=f"{new_r['title']}: {new_r['description']}",
                            req_by_code=req_by_code,
                        )
                    )
        else:
            # Deterministic offline clause & numeric quantity impact detector
            items.extend(self._deterministic_clause_impact(baseline_clauses, updated_clauses, current_requirements, req_by_code))

        # Dependency-graph ripple traversal across current_requirements
        directly_affected_codes = {it.code for it in items}
        ripple_codes: Set[str] = set()
        for r in current_requirements:
            deps = set(r.get("depends_on") or [])
            confs = set(r.get("conflict_with") or [])
            if (deps | confs) & directly_affected_codes and r["code"] not in directly_affected_codes:
                ripple_codes.add(r["code"])

        for rcode in sorted(ripple_codes):
            rr = req_by_code[rcode]
            items.append(
                self._make_item(
                    code=rcode,
                    title=rr["title"],
                    category=rr.get("category", "DEPENDENCY"),
                    change_type="DEPENDENCY_RIPPLE",
                    orig=f"{rr['title']} depends on {', '.join(rr.get('depends_on') or [])}",
                    upd="Dependent requirement requires verification after upstream modification.",
                    req_by_code=req_by_code,
                )
            )

        all_brief: List[str] = []
        all_scope: List[str] = []
        all_proposal: List[str] = []
        for it in items:
            for s in it.affected_brief_sections:
                if s not in all_brief:
                    all_brief.append(s)
            for s in it.affected_scope_areas:
                if s not in all_scope:
                    all_scope.append(s)
            for s in it.affected_proposal_sections:
                if s not in all_proposal:
                    all_proposal.append(s)

        added_c = sum(1 for i in items if i.change_type == "ADDED")
        mod_c = sum(1 for i in items if i.change_type == "MODIFIED")
        rem_c = sum(1 for i in items if i.change_type == "REMOVED")
        rip_c = sum(1 for i in items if i.change_type == "DEPENDENCY_RIPPLE")

        overview = (
            f"Detected {mod_c} modified, {added_c} added, {rem_c} removed item(s), "
            f"and {rip_c} dependency ripple impact(s). Revised scope and proposal require human review and client approval."
            if items
            else "No substantive scope or requirement changes detected between the baseline and updated request."
        )

        return ChangeImpactSummary(
            overview=overview,
            added_count=added_c,
            modified_count=mod_c,
            removed_count=rem_c,
            dependency_ripple_count=rip_c,
            affected_brief_sections=all_brief,
            affected_scope_areas=all_scope,
            affected_proposal_sections=all_proposal,
            workload_estimate_note="Requires human estimation",
            client_approval_required=True,
            human_review_required=True,
            items=items,
        )

    def _deterministic_clause_impact(
        self,
        baseline_clauses: List[str],
        updated_clauses: List[str],
        current_requirements: List[Dict[str, Any]],
        req_by_code: Dict[str, Dict[str, Any]],
    ) -> List[ChangeImpactItem]:
        items: List[ChangeImpactItem] = []
        base_set = {c.lower(): c for c in baseline_clauses}
        upd_set = {c.lower(): c for c in updated_clauses}

        removed_clauses = [orig for k, orig in base_set.items() if k not in upd_set]
        added_clauses = [upd for k, upd in upd_set.items() if k not in base_set]

        # Match changed clauses pairwise when quantities/phrases shift (e.g., "five pages" -> "ten pages")
        paired = min(len(removed_clauses), len(added_clauses))
        for idx in range(paired):
            old_c = removed_clauses[idx]
            new_c = added_clauses[idx]
            matched_req = self._best_matching_req(old_c, new_c, current_requirements)
            code = matched_req["code"] if matched_req else f"CHG-{idx + 1:03d}"
            cat = matched_req.get("category", "FUNCTIONAL") if matched_req else "FUNCTIONAL"
            old_q = _extract_numeric_quantities(old_c)
            new_q = _extract_numeric_quantities(new_c)
            title = matched_req["title"] if matched_req else "Scope Quantity / Clause Modification"
            if old_q and new_q and old_q != new_q:
                title = f"{title} ({', '.join(old_q)} -> {', '.join(new_q)})"
            items.append(
                self._make_item(
                    code=code,
                    title=title,
                    category=cat,
                    change_type="MODIFIED",
                    orig=old_c,
                    upd=new_c,
                    req_by_code=req_by_code,
                )
            )

        for rem in removed_clauses[paired:]:
            matched_req = self._best_matching_req(rem, "", current_requirements)
            items.append(
                self._make_item(
                    code=matched_req["code"] if matched_req else "CHG-REM",
                    title=matched_req["title"] if matched_req else rem[:60],
                    category=matched_req.get("category", "FUNCTIONAL") if matched_req else "FUNCTIONAL",
                    change_type="REMOVED",
                    orig=rem,
                    upd=None,
                    req_by_code=req_by_code,
                )
            )

        for idx, add in enumerate(added_clauses[paired:], start=1):
            items.append(
                self._make_item(
                    code=f"REQ-NEW-{idx:02d}",
                    title=add[:72],
                    category="FUNCTIONAL",
                    change_type="ADDED",
                    orig=None,
                    upd=add,
                    req_by_code=req_by_code,
                )
            )
        return items

    @staticmethod
    def _best_matching_req(
        old_clause: str, new_clause: str, reqs: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        tokens = set(re.findall(r"[a-z]{3,}", f"{old_clause} {new_clause}".lower()))
        best = None
        best_score = 0
        for r in reqs:
            r_tokens = set(
                re.findall(
                    r"[a-z]{3,}",
                    f"{r.get('title', '')} {r.get('description', '')} {r.get('source_evidence', '')}".lower(),
                )
            )
            overlap = len(tokens & r_tokens)
            if overlap > best_score:
                best_score = overlap
                best = r
        return best if best_score >= 1 else None

    @staticmethod
    def _make_item(
        code: str,
        title: str,
        category: str,
        change_type: str,
        orig: Optional[str],
        upd: Optional[str],
        req_by_code: Dict[str, Dict[str, Any]],
    ) -> ChangeImpactItem:
        brief_secs = list(_CATEGORY_TO_BRIEF.get(category, ["4. Functional Requirements", "3. Confirmed Scope"]))
        scope_areas = list(_CATEGORY_TO_SCOPE.get(category, ["Included Features"]))
        proposal_secs = [
            "Approved Project Scope",
            "Included Features" if change_type != "REMOVED" else "Excluded Features",
            "Deliverables",
            "Timeline and Milestones",
            "Estimated Cost",
        ]
        dependents = [
            r["code"]
            for r in req_by_code.values()
            if code in (r.get("depends_on") or [])
        ]
        return ChangeImpactItem(
            code=code,
            title=title,
            change_type=change_type,
            original_summary=orig,
            updated_summary=upd,
            affected_dependencies=dependents,
            affected_brief_sections=brief_secs,
            affected_scope_areas=scope_areas,
            affected_proposal_sections=proposal_secs,
            workload_impact="Requires human estimation",
        )
