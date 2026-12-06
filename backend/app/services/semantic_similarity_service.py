
from __future__ import annotations

from typing import TYPE_CHECKING, List, Tuple

if TYPE_CHECKING:
    import numpy as np


class SemanticSimilarityService:
    """Computes TF-IDF similarity lazily for duplicate detection and question deduplication."""

    def __init__(self) -> None:
        self._vectorizer = None

    def embed_texts(self, texts: List[str]):
        """Embeddings are unavailable in lightweight TF-IDF mode."""
        return None if texts else []

    def similarity_matrix(self, texts: List[str]) -> "np.ndarray":
        import numpy as np
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        n = len(texts)

        if n == 0:
            return np.zeros((0, 0))

        if n == 1:
            return np.ones((1, 1))

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english"
        )

        try:
            matrix = vectorizer.fit_transform(texts)
            return cosine_similarity(matrix)
        except ValueError:
            return np.eye(n)

    def find_similar_pairs(
        self,
        texts: List[str],
        threshold: float = 0.84
    ) -> List[Tuple[int, int, float]]:
        if len(texts) < 2:
            return []

        sim = self.similarity_matrix(texts)
        pairs = []

        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                score = float(sim[i, j])

                if score >= threshold:
                    pairs.append((i, j, round(score, 4)))

        return pairs
