"""Hybrid search: BM25 keyword ranking + dense embedding ranking, merged with RRF."""

import re

import numpy as np
from fastembed import TextEmbedding
from rank_bm25 import BM25Okapi

from app.config import EMBEDDING_MODEL, RRF_K, TOP_K
from app.ingest import Section, load_sections

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase words and numbers. '**NGN 80,000**' -> ['ngn', '80', '000']."""
    return TOKEN_PATTERN.findall(text.lower())


class Retriever:
    def __init__(self, sections: list[Section]):
        self.sections = sections
        texts = [s.search_text for s in sections]

        # Keyword index: scores sections that share rare words with the question.
        self.bm25 = BM25Okapi([tokenize(t) for t in texts])

        # Meaning index: one vector per section, computed once at startup.
        # The first run downloads the model; later runs load it from the cache.
        self.embedder = TextEmbedding(EMBEDDING_MODEL)
        self.vectors = self._normalise(np.array(list(self.embedder.passage_embed(texts))))

    @staticmethod
    def _normalise(vectors: np.ndarray) -> np.ndarray:
        # Unit-length vectors: a dot product is then the cosine similarity.
        return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)

    def _bm25_ranking(self, question: str) -> list[int]:
        scores = self.bm25.get_scores(tokenize(question))
        return list(np.argsort(-scores))  # section indexes, best first

    def _dense_ranking(self, question: str) -> list[int]:
        query = self._normalise(np.array(list(self.embedder.query_embed([question])))[0])
        scores = self.vectors @ query
        return list(np.argsort(-scores))

    def search(self, question: str, top_k: int = TOP_K) -> list[Section]:
        # Reciprocal rank fusion: each ranking gives a section 1 / (k + rank).
        # It uses positions only, so the two very different score scales never mix.
        fused: dict[int, float] = {}
        for ranking in (self._bm25_ranking(question), self._dense_ranking(question)):
            for rank, index in enumerate(ranking, start=1):
                fused[index] = fused.get(index, 0.0) + 1.0 / (RRF_K + rank)
        best = sorted(fused, key=fused.get, reverse=True)[:top_k]
        return [self.sections[i] for i in best]


if __name__ == "__main__":
    # Quick check: python -m app.retriever
    # Prints the top 8 sections for each of the 15 test questions.
    import csv

    from app.config import ROOT

    retriever = Retriever(load_sections())
    with open(ROOT / "docs" / "test_questions.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hits = retriever.search(row["question"])
            labels = [f"{s.doc_id[:2]}#{s.number}" for s in hits]
            print(f"Q{row['id']:>2}: {'  '.join(labels)}   | {row['question'][:60]}")
