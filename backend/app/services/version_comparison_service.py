from typing import Any, Dict, List, Optional

from app.models.schemas import RequirementDiffItem, RequirementVersionOut, SectionDiffItem, VersionCompareOut


def _as_list(val: Any) -> List[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x) for x in val]
    return [str(val)]


def _diff_named_sections(
    before_map: Dict[str, List[str]],
    after_map: Dict[str, List[str]],
) -> List[SectionDiffItem]:
    items: List[SectionDiffItem] = []
    all_sections = list(dict.fromkeys(list(before_map.keys()) + list(after_map.keys())))
    for sec in all_sections:
        b = before_map.get(sec, [])
        a = after_map.get(sec, [])
        b_set = set(b)
        a_set = set(a)
        added = [x for x in a if x not in b_set]
        removed = [x for x in b if x not in a_set]
        if not b and a:
            ctype = "ADDED"
        elif b and not a:
            ctype = "REMOVED"
        elif added or removed:
            ctype = "MODIFIED"
        else:
            ctype = "UNCHANGED"
        items.append(
            SectionDiffItem(
                section=sec,
                change_type=ctype,
                before_items=b,
                after_items=a,
                added_items=added,
                removed_items=removed,
            )
        )
    return items


class VersionComparisonService:
    """Deterministic side-by-side comparison across requirements, briefs, scopes, and proposals."""

    def compare_project_versions(
        self,
        project_id: str,
        current_requirements: List[Dict[str, Any]],
        req_versions: List[Dict[str, Any]],
        brief_versions: List[Dict[str, Any]],
        scope_versions: List[Dict[str, Any]],
        proposal_versions: List[Dict[str, Any]],
        from_req_version: Optional[int] = None,
        to_req_version: Optional[int] = None,
    ) -> VersionCompareOut:
        sorted_rv = sorted(req_versions, key=lambda v: int(v.get("version_number", 0)))
        rv_out = [
            RequirementVersionOut(
                id=v["id"],
                project_id=project_id,
                version_number=int(v["version_number"]),
                trigger_event=v.get("trigger_event", "ANALYSIS"),
                requirements_count=len(v.get("requirements_snapshot") or []),
                requirements_snapshot=v.get("requirements_snapshot") or [],
                created_at=v["created_at"],
            )
            for v in reversed(sorted_rv)
        ]

        # Select comparison baseline and target requirement lists
        before_reqs: List[Dict[str, Any]] = []
        after_reqs: List[Dict[str, Any]] = current_requirements
        resolved_from: Optional[int] = from_req_version
        resolved_to: Optional[int] = to_req_version

        if sorted_rv:
            by_num = {int(v["version_number"]): v for v in sorted_rv}
            if len(sorted_rv) >= 2:
                prev_v = by_num.get(from_req_version) if from_req_version else sorted_rv[-2]
                curr_v = by_num.get(to_req_version) if to_req_version else sorted_rv[-1]
                if prev_v and curr_v:
                    before_reqs = prev_v.get("requirements_snapshot") or []
                    after_reqs = curr_v.get("requirements_snapshot") or []
                    resolved_from = int(prev_v["version_number"])
                    resolved_to = int(curr_v["version_number"])
            else:
                only_v = sorted_rv[0]
                before_reqs = only_v.get("requirements_snapshot") or []
                after_reqs = current_requirements or before_reqs
                resolved_from = int(only_v["version_number"])
                resolved_to = int(only_v["version_number"])

        added, removed, modified, unchanged, resolved_amb, new_conflicts = self.diff_requirements(
            before_reqs, after_reqs
        )

        brief_diff = self._diff_briefs(brief_versions)
        scope_diff = self._diff_scopes(scope_versions)
        proposal_diff = self._diff_proposals(proposal_versions)

        return VersionCompareOut(
            project_id=project_id,
            requirement_versions=rv_out,
            from_req_version=resolved_from,
            to_req_version=resolved_to,
            added_requirements=added,
            removed_requirements=removed,
            modified_requirements=modified,
            unchanged_requirements=unchanged,
            resolved_ambiguities=resolved_amb,
            newly_introduced_conflicts=new_conflicts,
            brief_comparison=brief_diff,
            scope_comparison=scope_diff,
            proposal_comparison=proposal_diff,
        )

    @staticmethod
    def diff_requirements(
        before: List[Dict[str, Any]],
        after: List[Dict[str, Any]],
    ) -> tuple[
        List[RequirementDiffItem],
        List[RequirementDiffItem],
        List[RequirementDiffItem],
        List[RequirementDiffItem],
        List[RequirementDiffItem],
        List[RequirementDiffItem],
    ]:
        before_map = {r["code"]: r for r in before if r.get("code")}
        after_map = {r["code"]: r for r in after if r.get("code")}
        all_codes = sorted(set(before_map.keys()) | set(after_map.keys()))

        added: List[RequirementDiffItem] = []
        removed: List[RequirementDiffItem] = []
        modified: List[RequirementDiffItem] = []
        unchanged: List[RequirementDiffItem] = []
        resolved_amb: List[RequirementDiffItem] = []
        new_conflicts: List[RequirementDiffItem] = []

        tracked_fields = ("title", "description", "status", "human_review_status", "source_evidence", "confidence_score")
        for code in all_codes:
            b = before_map.get(code)
            a = after_map.get(code)
            if b is None and a is not None:
                is_conf = a.get("status") == "CONFLICTING" or bool(a.get("conflict_with"))
                item = RequirementDiffItem(
                    code=code,
                    change_type="ADDED",
                    title=a.get("title", code),
                    previous=None,
                    current=a,
                    changed_fields=["created"],
                    newly_introduced_conflict=is_conf,
                    source_evidence=a.get("source_evidence"),
                    source_span=a.get("source_span"),
                )
                added.append(item)
                if is_conf:
                    new_conflicts.append(item)
            elif b is not None and a is None:
                item = RequirementDiffItem(
                    code=code,
                    change_type="REMOVED",
                    title=b.get("title", code),
                    previous=b,
                    current=None,
                    changed_fields=["removed"],
                    source_evidence=b.get("source_evidence"),
                    source_span=b.get("source_span"),
                )
                removed.append(item)
            elif b is not None and a is not None:
                changed = [f for f in tracked_fields if b.get(f) != a.get(f)]
                res_amb = b.get("status") in ("MISSING", "AMBIGUOUS") and a.get("status") == "CONFIRMED"
                b_conf = set(b.get("conflict_with") or [])
                a_conf = set(a.get("conflict_with") or [])
                new_conf = (b.get("status") != "CONFLICTING" and a.get("status") == "CONFLICTING") or bool(a_conf - b_conf)
                ctype = "MODIFIED" if changed else "UNCHANGED"
                item = RequirementDiffItem(
                    code=code,
                    change_type=ctype,
                    title=a.get("title", code),
                    previous=b,
                    current=a,
                    changed_fields=changed,
                    resolved_ambiguity=res_amb,
                    newly_introduced_conflict=new_conf,
                    source_evidence=a.get("source_evidence") or b.get("source_evidence"),
                    source_span=a.get("source_span") or b.get("source_span"),
                )
                if changed:
                    modified.append(item)
                else:
                    unchanged.append(item)
                if res_amb:
                    resolved_amb.append(item)
                if new_conf:
                    new_conflicts.append(item)

        return added, removed, modified, unchanged, resolved_amb, new_conflicts

    @staticmethod
    def _diff_briefs(brief_versions: List[Dict[str, Any]]) -> List[SectionDiffItem]:
        if not brief_versions:
            return []
        ordered = sorted(brief_versions, key=lambda v: int(v.get("version_number", 0)))
        prev = ordered[-2]["content"] if len(ordered) >= 2 else {}
        curr = ordered[-1]["content"]
        fields = [
            ("project_overview", "1. Project Overview"),
            ("project_objectives", "2. Project Objectives"),
            ("confirmed_scope", "3. Confirmed Scope"),
            ("functional_requirements", "4. Functional Requirements"),
            ("non_functional_requirements", "5. Non-Functional Requirements"),
            ("user_roles", "6. User Roles"),
            ("deliverables", "7. Deliverables"),
            ("constraints", "8. Constraints"),
            ("dependencies", "9. Dependencies"),
            ("unresolved_questions", "10. Unresolved Questions"),
            ("assumptions_requiring_approval", "11. Assumptions Requiring Approval"),
            ("acceptance_criteria", "12. Acceptance Criteria"),
        ]
        b_map = {label: _as_list(prev.get(k)) for k, label in fields}
        a_map = {label: _as_list(curr.get(k)) for k, label in fields}
        return _diff_named_sections(b_map, a_map)

    @staticmethod
    def _diff_scopes(scope_versions: List[Dict[str, Any]]) -> List[SectionDiffItem]:
        if not scope_versions:
            return []
        ordered = sorted(scope_versions, key=lambda v: int(v.get("version_number", 0)))
        prev = ordered[-2]["content"] if len(ordered) >= 2 else {}
        curr = ordered[-1]["content"]
        fields = [
            ("scope_summary", "Scope Summary"),
            ("included_features", "Included Features"),
            ("included_functionalities", "Included Functionalities"),
            ("agreed_deliverables", "Agreed Deliverables"),
            ("explicitly_excluded", "Explicitly Excluded"),
            ("not_in_approved_scope", "Not In Approved Scope"),
        ]
        b_map = {label: _as_list(prev.get(k)) for k, label in fields}
        a_map = {label: _as_list(curr.get(k)) for k, label in fields}
        b_map["AI-Suggested Additional Requirements"] = [
            f"{s.get('title', '')}: {s.get('description', '')}"
            for s in (prev.get("additional_requirements") or [])
        ]
        a_map["AI-Suggested Additional Requirements"] = [
            f"{s.get('title', '')}: {s.get('description', '')}"
            for s in (curr.get("additional_requirements") or [])
        ]
        return _diff_named_sections(b_map, a_map)

    @staticmethod
    def _diff_proposals(proposal_versions: List[Dict[str, Any]]) -> List[SectionDiffItem]:
        if not proposal_versions:
            return []
        ordered = sorted(proposal_versions, key=lambda v: int(v.get("version_number", 0)))
        prev = ordered[-2]["content"] if len(ordered) >= 2 else {}
        curr = ordered[-1]["content"]
        fields = [
            ("proposal_title", "Proposal Title"),
            ("project_overview", "Project Overview"),
            ("approved_project_scope", "Approved Project Scope"),
            ("included_features", "Included Features"),
            ("excluded_features", "Excluded Features"),
            ("optional_features", "Optional Features"),
            ("deliverables", "Deliverables"),
            ("timeline_and_milestones", "Timeline and Milestones"),
            ("estimated_cost", "Estimated Cost"),
            ("terms_and_conditions", "Terms and Conditions"),
        ]
        b_map = {label: _as_list(prev.get(k)) for k, label in fields}
        a_map = {label: _as_list(curr.get(k)) for k, label in fields}
        return _diff_named_sections(b_map, a_map)
