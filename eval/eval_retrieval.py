#!/usr/bin/env python3
"""Retrieval-evaluation harness (key-free).

Measures whether the right page is retrieved for a set of labelled questions:
  Hit Rate@k - fraction of questions where the correct (source, page) is in top-k
  MRR        - mean reciprocal rank of the first correct hit
  Recall@k   - same as Hit Rate@k here (one relevant page per question)

Also reports the validation gate's behaviour so we can see it isn't silently
rejecting valid questions. Run `python cli.py ingest --recreate` first.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inspectiq.config import TOP_K, MIN_SCORE
from inspectiq.embeddings import embed_query
from inspectiq.store import get_client, search

HERE = Path(__file__).parent


def correct(hit, item) -> bool:
    return hit.payload["source"] == item["source"] and hit.payload["page"] == item["page"]


def main(k: int = TOP_K):
    questions = json.loads((HERE / "questions.json").read_text())
    client = get_client()

    hits_at_k = 0
    rr_sum = 0.0
    gated = 0
    rows = []
    for item in questions:
        results = search(client, embed_query(item["q"]), k)
        rank = next((i for i, h in enumerate(results, 1) if correct(h, item)), None)
        best = max((h.score for h in results), default=0.0)
        if rank:
            hits_at_k += 1
            rr_sum += 1.0 / rank
        if best < MIN_SCORE:
            gated += 1
        rows.append((item["q"][:48], rank or "-", round(best, 3)))

    n = len(questions)
    print(f"Korpus: {n} frågor | top_k={k} | gate-tröskel={MIN_SCORE}\n")
    print(f"{'fråga':50} {'rank':>5} {'best':>6}")
    for q, rank, best in rows:
        print(f"{q:50} {str(rank):>5} {best:>6}")
    print()
    print(f"Hit Rate@{k}: {hits_at_k / n:.3f}")
    print(f"MRR:         {rr_sum / n:.3f}")
    print(f"Recall@{k}:   {hits_at_k / n:.3f}")
    print(f"Gate-fällda (best < {MIN_SCORE}): {gated}/{n} "
          f"(förväntat 0 - alla frågor har svar i underlaget)")


if __name__ == "__main__":
    main()
