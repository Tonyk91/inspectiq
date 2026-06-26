"""Local embeddings via sentence-transformers (multilingual e5).

e5 models are trained with asymmetric prefixes: documents are embedded as
"passage: ..." and search queries as "query: ...". Getting this wrong quietly
degrades retrieval, so the prefixing lives here and nowhere else.
"""
from functools import lru_cache
from sentence_transformers import SentenceTransformer

from .config import EMBED_MODEL


@lru_cache(maxsize=1)
def _model() -> SentenceTransformer:
    return SentenceTransformer(EMBED_MODEL)


def embed_passages(texts: list[str]) -> list[list[float]]:
    inputs = [f"passage: {t}" for t in texts]
    vecs = _model().encode(inputs, normalize_embeddings=True, show_progress_bar=False)
    return [v.tolist() for v in vecs]


def embed_query(text: str) -> list[float]:
    vec = _model().encode(f"query: {text}", normalize_embeddings=True,
                          show_progress_bar=False)
    return vec.tolist()
