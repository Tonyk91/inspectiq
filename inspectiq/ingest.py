"""PDF ingestion: parse -> page-aware chunks -> embed -> Qdrant.

Every chunk keeps its source filename and page number so answers can cite
"enligt <fil> sid N". Page-level granularity is what makes the citations
trustworthy.
"""
import uuid
from pathlib import Path

import pdfplumber

from .config import CHUNK_CHARS, CHUNK_OVERLAP
from .embeddings import embed_passages
from .store import get_client, ensure_collection, upsert


def extract_pages(pdf_path: Path) -> list[tuple[int, str]]:
    """Return [(page_number, text), ...] (1-indexed)."""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            pages.append((i, text))
    return pages


def chunk_text(text: str, size: int = CHUNK_CHARS, overlap: int = CHUNK_OVERLAP):
    """Greedy char-window chunking that prefers to break on paragraph/sentence
    boundaries so a chunk doesn't end mid-word."""
    text = text.strip()
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            window = text[start:end]
            brk = max(window.rfind("\n"), window.rfind(". "))
            if brk > size * 0.5:  # only honour the break if it's not too early
                end = start + brk + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def ingest_pdf(pdf_path: Path, doc_type: str, recreate: bool = False) -> int:
    client = get_client()
    ensure_collection(client, recreate=recreate)

    ids, vectors, payloads = [], [], []
    texts_to_embed, meta = [], []
    for page_no, page_text in extract_pages(pdf_path):
        for ci, chunk in enumerate(chunk_text(page_text)):
            texts_to_embed.append(chunk)
            meta.append((page_no, ci, chunk))

    if not texts_to_embed:
        return 0

    vecs = embed_passages(texts_to_embed)
    for (page_no, ci, chunk), vec in zip(meta, vecs):
        ids.append(str(uuid.uuid4()))
        vectors.append(vec)
        payloads.append({
            "source": pdf_path.name,
            "doc_type": doc_type,
            "page": page_no,
            "chunk_index": ci,
            "text": chunk,
        })

    upsert(client, ids, vectors, payloads)
    return len(ids)
