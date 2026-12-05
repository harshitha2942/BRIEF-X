import re
from typing import Dict, List, Tuple

VAGUE_QUALIFIER_PATTERNS: List[Tuple[str, str]] = [
    (r"\bquickly\b|\basap\b|\bsoon\b|\bfast\b", "Timeline or performance expectation is stated without measurable SLA or target date."),
    (r"\bpayment(s)?\b", "Payment mentioned without specifying gateway, currency, methods, or refund rules."),
    (r"\bdelivery\b|\bshipping\b", "Delivery mentioned without fulfillment workflow, carrier integration, or tracking details."),
    (r"\bscalable\b|\bhigh performance\b", "Scalability/performance target lacks quantitative load or latency metrics."),
    (r"\bmobile[- ]friendly\b|\bresponsive\b", "Mobile support stated without clarifying responsive web vs native iOS/Android apps or breakpoints."),
    (r"\bsecure\b|\bsecurity\b", "Security requirement lacks compliance standard, auth method, or data protection specifics."),
]


class AmbiguityDetectionService:
    """Deterministic ambiguity checks complementing AI classification."""

    def detect_vague_terms(self, text: str) -> List[str]:
        reasons: List[str] = []
        lowered = (text or "").lower()
        for pattern, reason in VAGUE_QUALIFIER_PATTERNS:
            if re.search(pattern, lowered):
                reasons.append(reason)
        return reasons

    def audit_requirement(self, requirement: Dict) -> Dict:
        """Flag confirmed requirements that contain obvious underspecified terms without specifics."""
        status = requirement.get("status")
        evidence = requirement.get("source_evidence") or ""
        desc = requirement.get("description") or ""
        if status == "CONFIRMED":
            # Only flag if the evidence itself is short/vague and no specifics are present in description
            combined = f"{requirement.get('title', '')} {desc}"
            vague_hits = self.detect_vague_terms(evidence)
            if vague_hits and len(desc.split()) < 14:
                flags = list(requirement.get("validation_flags") or [])
                if "POTENTIAL_AMBIGUITY" not in flags:
                    flags.append("POTENTIAL_AMBIGUITY")
                requirement["validation_flags"] = flags
                requirement["needs_human_review"] = True
        return requirement
