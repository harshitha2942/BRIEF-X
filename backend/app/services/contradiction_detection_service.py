import re
from typing import Any, Dict, List, Tuple

from app.models.schemas import LLMConflictAnalysisPayload
from app.services.ai.base import LLMProvider, load_prompt, wrap_untrusted_input

# Heuristic opposing-term pairs to flag potential contradictions for human review
OPPOSING_RULES: List[Tuple[str, str, str, bool]] = [
    (
        r"\bpublic\b|\bopen to everyone\b|\bno login\b",
        r"\bonly registered\b|\bregistered users only\b|\blogin required for all\b|\bauthentication required on every\b|\bauthenticated users only\b",
        "One statement requires public access while another restricts all pages to registered/authenticated users. Verify if public landing pages + protected app pages reconcile this.",
        True,
    ),
    (
        r"\boffline[- ]only\b|\bno internet\b",
        r"\breal[- ]time cloud\b|\blive sync\b|\bcloud[- ]only\b",
        "Offline-only constraint may conflict with real-time cloud synchronization.",
        False,
    ),
    (
        r"\bfree\b|\bno cost\b|\bno payment\b",
        r"\bsubscription\b|\bpaid plan\b|\bcheckout\b|\bpayment gateway\b",
        "Free-access statement may conflict with paid/checkout requirement unless freemium tiers are intended.",
        True,
    ),
]


class ContradictionDetectionService:
    """Detects potential requirement contradictions using deterministic rules and optional AI review."""

    def detect_deterministic_conflicts(
        self, raw_text: str, requirements: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for idx_a in range(len(requirements)):
            for idx_b in range(idx_a + 1, len(requirements)):
                req_a = requirements[idx_a]
                req_b = requirements[idx_b]
                text_a = f"{req_a.get('title', '')} {req_a.get('description', '')} {req_a.get('source_evidence', '')}".lower()
                text_b = f"{req_b.get('title', '')} {req_b.get('description', '')} {req_b.get('source_evidence', '')}".lower()

                for pat_1, pat_2, explanation, reconcilable in OPPOSING_RULES:
                    matched = (
                        re.search(pat_1, text_a) and re.search(pat_2, text_b)
                    ) or (
                        re.search(pat_2, text_a) and re.search(pat_1, text_b)
                    )
                    if matched:
                        findings.append(
                            {
                                "code_a": req_a["code"],
                                "code_b": req_b["code"],
                                "explanation": explanation,
                                "reconcilable": reconcilable,
                            }
                        )

        # Also check raw_text single-sentence contradictions (e.g. "must be public, but only registered users...")
        if not findings and raw_text:
            lowered = raw_text.lower()
            for pat_1, pat_2, explanation, reconcilable in OPPOSING_RULES:
                if re.search(pat_1, lowered) and re.search(pat_2, lowered):
                    findings.append(
                        {
                            "code_a": requirements[0]["code"] if requirements else "REQ-001",
                            "code_b": requirements[1]["code"] if len(requirements) > 1 else "REQ-001",
                            "explanation": explanation,
                            "reconcilable": reconcilable,
                        }
                    )
        return findings

    def detect_with_llm(
        self,
        llm: LLMProvider,
        raw_text: str,
        requirements: List[Dict[str, Any]],
    ) -> LLMConflictAnalysisPayload:
        system_prompt = load_prompt("detect_contradictions.txt")
        req_lines = "\n".join(
            f"- {r['code']} ({r['status']}): {r['title']} — {r['description']} [Evidence: {r.get('source_evidence')}]"
            for r in requirements
        )
        user_prompt = (
            wrap_untrusted_input("original_request", raw_text)
            + "\n\nEXTRACTED REQUIREMENTS:\n"
            + req_lines
        )
        return llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=LLMConflictAnalysisPayload,
        )
