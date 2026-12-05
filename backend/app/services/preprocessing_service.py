import re
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class SentenceSpan:
    text: str
    start: int
    end: int


class PreprocessingService:
    """NLP preprocessing service using spaCy (when available) with deterministic sentence-span fallback."""

    def __init__(self) -> None:
        self._nlp = self._load_spacy()

    @staticmethod
    def _load_spacy():
        try:
            import spacy  # type: ignore

            try:
                return spacy.load("en_core_web_sm")
            except Exception:
                nlp = spacy.blank("en")
                if "sentencizer" not in nlp.pipe_names:
                    nlp.add_pipe("sentencizer")
                return nlp
        except Exception:
            return None

    def normalize_whitespace(self, text: str) -> str:
        cleaned = re.sub(r"\r\n?", "\n", text or "")
        cleaned = re.sub(r"[ \t]+", " ", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    def split_sentences(self, text: str) -> List[SentenceSpan]:
        if not text:
            return []
        if self._nlp is not None:
            doc = self._nlp(text)
            spans = [
                SentenceSpan(text=sent.text.strip(), start=sent.start_char, end=sent.end_char)
                for sent in doc.sents
                if sent.text.strip()
            ]
            if spans:
                return spans

        spans: List[SentenceSpan] = []
        for match in re.finditer(r"[^.!?\n]+(?:[.!?]+|\n|$)", text):
            raw = match.group(0)
            stripped = raw.strip()
            if stripped:
                offset = raw.find(stripped)
                spans.append(
                    SentenceSpan(
                        text=stripped,
                        start=match.start() + offset,
                        end=match.start() + offset + len(stripped),
                    )
                )
        return spans

    def locate_evidence_span(
        self, evidence: Optional[str], raw_text: str, normalized_text: Optional[str] = None
    ) -> Tuple[bool, Optional[dict]]:
        """Verify whether `evidence` occurs in raw_text or normalized_text and return character span."""
        if not evidence or not evidence.strip():
            return False, None

        needle = evidence.strip().strip('"\'')
        if len(needle) < 3:
            return False, None

        for source in (raw_text, normalized_text or ""):
            if not source:
                continue
            idx = source.lower().find(needle.lower())
            if idx != -1:
                return True, {"start": idx, "end": idx + len(needle)}

        # Token overlap check for minor punctuation/whitespace differences
        needle_norm = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", needle.lower())).strip()
        if not needle_norm:
            return False, None

        for sent in self.split_sentences(raw_text):
            sent_norm = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", sent.text.lower())).strip()
            if needle_norm in sent_norm or (len(sent_norm) >= 6 and sent_norm in needle_norm):
                return True, {"start": sent.start, "end": sent.end}

        # Word-overlap fallback (>= 75% of evidence content words present in a single sentence)
        needle_words = {w for w in needle_norm.split() if len(w) > 2}
        if len(needle_words) >= 2:
            for sent in self.split_sentences(raw_text):
                sent_words = {
                    w
                    for w in re.sub(r"[^\w\s]", " ", sent.text.lower()).split()
                    if len(w) > 2
                }
                if len(needle_words & sent_words) / len(needle_words) >= 0.75:
                    return True, {"start": sent.start, "end": sent.end}

        return False, None
