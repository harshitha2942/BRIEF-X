import re
from dataclasses import dataclass
from typing import Dict


LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
}

_ROMAN_HINTS: Dict[str, tuple[str, ...]] = {
    "hi": ("chahiye", "banana", "bana", "karna", "hoga", "aur", "mera", "aapka", "banao", "jaldi"),
    "ta": ("venum", "pannunga", "irukkanum", "unga", "namakku", "seiyanum", "kandippa"),
    "te": ("kavali", "cheyali", "undali", "naku", "meeru", "tvaraga", "manchi"),
}


@dataclass
class LanguageDetectionResult:
    language_code: str
    language_name: str
    confidence: float
    is_mixed: bool
    script_counts: Dict[str, int]


class LanguageService:
    """Deterministic multilingual script/token detection paired with LLM language alignment."""

    @staticmethod
    def get_language_name(code: str) -> str:
        norm = (code or "en").strip().lower()[:10]
        return LANGUAGE_NAMES.get(norm, norm.upper())

    def detect_language(self, text: str) -> LanguageDetectionResult:
        cleaned = (text or "").strip()
        if not cleaned:
            return LanguageDetectionResult("en", "English", 1.0, False, {"en": 0})

        hi_chars = len(re.findall(r"[\u0900-\u097F]", cleaned))
        ta_chars = len(re.findall(r"[\u0B80-\u0BFF]", cleaned))
        te_chars = len(re.findall(r"[\u0C00-\u0C7F]", cleaned))
        latin_chars = len(re.findall(r"[A-Za-z]", cleaned))

        counts = {"hi": hi_chars, "ta": ta_chars, "te": te_chars, "en": latin_chars}
        indic_total = hi_chars + ta_chars + te_chars
        total_alpha = indic_total + latin_chars

        if indic_total > 0 and total_alpha > 0:
            dominant = max(("hi", "ta", "te"), key=lambda c: counts[c])
            dom_ratio = counts[dominant] / total_alpha
            is_mixed = latin_chars >= 6
            # Strong confidence when script chars clearly appear, scaled appropriately for mixed code-switching
            conf = round(min(0.99, max(0.68, 0.72 + (dom_ratio * 0.27))), 3)
            return LanguageDetectionResult(
                language_code=dominant,
                language_name=self.get_language_name(dominant),
                confidence=conf,
                is_mixed=is_mixed,
                script_counts=counts,
            )

        # Check transliterated Hinglish / Tanglish / Tenglish cues in Roman script
        lowered_words = set(re.findall(r"[a-z]+", cleaned.lower()))
        best_lang = "en"
        best_hits = 0
        for lang, cues in _ROMAN_HINTS.items():
            hits = sum(1 for w in cues if w in lowered_words)
            if hits > best_hits:
                best_hits = hits
                best_lang = lang

        if best_hits >= 2:
            return LanguageDetectionResult(
                language_code=best_lang,
                language_name=self.get_language_name(best_lang),
                confidence=round(min(0.85, 0.65 + best_hits * 0.06), 3),
                is_mixed=True,
                script_counts=counts,
            )

        return LanguageDetectionResult(
            language_code="en",
            language_name="English",
            confidence=0.98 if latin_chars > 0 else 0.75,
            is_mixed=False,
            script_counts=counts,
        )
