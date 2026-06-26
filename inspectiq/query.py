"""Grounded question answering over ingested documents.

Flow: embed question -> retrieve from Qdrant -> validation gate -> grounded
generation with Claude. The model is instructed to answer *only* from the
retrieved context and to cite page numbers; if the answer isn't in the context
it must say so rather than invent one.

Without an ANTHROPIC_API_KEY the function still returns the retrieved,
page-cited evidence - retrieval is fully verifiable offline; only the final
natural-language synthesis needs the key.
"""
from dataclasses import dataclass

from .config import TOP_K, ANTHROPIC_API_KEY, ANTHROPIC_MODEL
from .embeddings import embed_query
from .store import get_client, search
from .gate import retrieval_gate

SYSTEM = (
    "Du är en assistent för fastighetsförvaltning som svarar på frågor om "
    "besiktningsprotokoll och fakturor. Svara ENDAST utifrån de givna "
    "utdragen. Varje påstående ska ha en källhänvisning i formatet "
    "(källa, sid N). Om svaret inte framgår av utdragen, skriv exakt: "
    "'Framgår ej av underlaget.' Hitta aldrig på uppgifter."
)


@dataclass
class Answer:
    question: str
    answer: str
    needs_review: bool
    best_score: float
    citations: list[dict]
    gate_reason: str = ""


def _format_context(hits) -> str:
    blocks = []
    for h in hits:
        p = h.payload
        blocks.append(f"[{p['source']}, sid {p['page']}]\n{p['text']}")
    return "\n\n---\n\n".join(blocks)


def ask(question: str, top_k: int = TOP_K, doc_type: str | None = None) -> Answer:
    client = get_client()
    qvec = embed_query(question)
    hits = search(client, qvec, top_k, doc_type=doc_type)

    gate = retrieval_gate(hits)
    citations = [
        {"source": h.payload["source"], "page": h.payload["page"],
         "score": round(h.score, 3)}
        for h in hits
    ]

    if not gate.passed:
        return Answer(question, "Framgår ej av underlaget (kräver mänsklig "
                      "granskning).", True, gate.best_score, citations,
                      gate.reason)

    if not ANTHROPIC_API_KEY:
        return Answer(
            question,
            "[ANTHROPIC_API_KEY saknas - returnerar källutdrag utan syntes. "
            "Retrieval verifierad: se citations.]",
            False, gate.best_score, citations,
            "Generationssteget hoppat över (ingen nyckel).",
        )

    import anthropic
    client_ai = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    msg = client_ai.messages.create(
        model=ANTHROPIC_MODEL,
        max_tokens=600,
        system=SYSTEM,
        messages=[{
            "role": "user",
            "content": f"Utdrag:\n\n{_format_context(hits)}\n\nFråga: {question}",
        }],
    )
    text = "".join(b.text for b in msg.content if b.type == "text").strip()
    needs_review = "framgår ej" in text.lower()
    return Answer(question, text, needs_review, gate.best_score, citations,
                  gate.reason)
