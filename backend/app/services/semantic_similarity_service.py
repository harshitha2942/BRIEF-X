from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class SemanticSimilarityService:
    """Computes embeddings and pairwise semantic similarity for duplicate detection and dedup."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._st_model = None
        self._st_attempted = False

    def _get_st_model(self):
        if self._st_attempted:
            return self._st_model
        self._st_attempted = True
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._st_model = SentenceTransformer(self.model_name, local_files_only=True)
        except Exception:
            self._st_model = None
        return self._st_model

    def embed_texts(self, texts: List[str]) -> Optional[List[List[float]]]:
        if not texts:
            return []
        model = self._get_st_model()
        if model is None:
            return None
        vectors = model.encode(texts, normalize_embeddings=True)
        return [vec.tolist() for vec in vectors]

    def similarity_matrix(self, texts: List[str]) -> np.ndarray:
        n = len(texts)
        if n == 0:
            return np.zeros((0, 0))
        if n == 1:
            return np.ones((1, 1))

        model = self._get_st_model()
        if model is not None:
            embeddings = model.encode(texts, normalize_embeddings=True)
            return cosine_similarity(embeddings)

        # Deterministic offline TF-IDF character+word fallback
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        try:
            matrix = vectorizer.fit_transform(texts)
            return cosine_similarity(matrix)
        except ValueError:
            return np.eye(n)

    def find_similar_pairs(
        self, texts: List[str], threshold: float = 0.84
    ) -> List[Tuple[int, int, float]]:
        sim = self.similarity_matrix(texts)
        pairs: List[Tuple[int, int, float]] = []
        n = len(texts)
        for i in range(n):
            for j in range(i + 1, n):
                score = float(sim[i, j])
                if score >= threshold:
                    pairs.append((i, j, round(score, 4)))
        return pairs
