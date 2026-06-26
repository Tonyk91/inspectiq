"""Central configuration. Everything is overridable via environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --- Embeddings ---------------------------------------------------------------
# Multilingual model: the corpus is Swedish, so an English-only model (e.g.
# bge-small-en) would retrieve poorly. e5 models expect "query:" / "passage:"
# prefixes, handled in embeddings.py. 384-dim, runs locally, no API key.
EMBED_MODEL = os.getenv("INSPECTIQ_EMBED_MODEL", "intfloat/multilingual-e5-small")
EMBED_DIM = 384

# --- Chunking -----------------------------------------------------------------
CHUNK_CHARS = int(os.getenv("INSPECTIQ_CHUNK_CHARS", "900"))
CHUNK_OVERLAP = int(os.getenv("INSPECTIQ_CHUNK_OVERLAP", "150"))

# --- Qdrant -------------------------------------------------------------------
# If QDRANT_URL is set (e.g. http://localhost:6333 from docker-compose), use the
# server. Otherwise fall back to an embedded on-disk Qdrant - same client API,
# no Docker required. This is the local/server toggle.
QDRANT_URL = os.getenv("QDRANT_URL")  # e.g. "http://localhost:6333"
QDRANT_PATH = os.getenv("INSPECTIQ_QDRANT_PATH", str(ROOT / "data" / "qdrant"))
COLLECTION = os.getenv("INSPECTIQ_COLLECTION", "documents")

# --- Retrieval / gate ---------------------------------------------------------
TOP_K = int(os.getenv("INSPECTIQ_TOP_K", "5"))
# Below this best-match cosine score we don't trust the context enough to answer;
# the validation gate routes the question to a human instead of guessing.
MIN_SCORE = float(os.getenv("INSPECTIQ_MIN_SCORE", "0.80"))

# --- Claude -------------------------------------------------------------------
ANTHROPIC_MODEL = os.getenv("INSPECTIQ_MODEL", "claude-opus-4-8")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

SAMPLES = ROOT / "samples"
