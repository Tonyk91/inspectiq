#!/usr/bin/env python3
"""InspectIQ CLI.

  python cli.py ingest                      # ingest the sample PDFs
  python cli.py ingest --pdf x.pdf --type faktura
  python cli.py ask "Vilka akuta anmärkningar finns?"
  python cli.py audit-invoice               # audit samples/faktura.pdf
"""
import argparse
import json
from pathlib import Path

from inspectiq.config import SAMPLES, QDRANT_URL, EMBED_MODEL
from inspectiq.ingest import ingest_pdf
from inspectiq.query import ask
from inspectiq.anomaly import audit_pdf


def cmd_ingest(args):
    where = QDRANT_URL or "embedded (local)"
    print(f"Qdrant: {where} | embeddings: {EMBED_MODEL}")
    if args.pdf:
        n = ingest_pdf(Path(args.pdf), args.type, recreate=args.recreate)
        print(f"  {args.pdf}: {n} chunks")
        return
    targets = [
        (SAMPLES / "besiktningsprotokoll.pdf", "besiktning"),
        (SAMPLES / "faktura.pdf", "faktura"),
    ]
    first = True
    for path, dtype in targets:
        n = ingest_pdf(path, dtype, recreate=args.recreate and first)
        print(f"  {path.name}: {n} chunks ({dtype})")
        first = False


def cmd_ask(args):
    a = ask(args.question, doc_type=args.type)
    print(f"\nFråga: {a.question}")
    print(f"Svar:  {a.answer}")
    print(f"\nbest_score={a.best_score:.3f}  needs_review={a.needs_review}")
    if a.gate_reason:
        print(f"gate: {a.gate_reason}")
    print("källor:")
    for c in a.citations:
        print(f"  - {c['source']} sid {c['page']} (score {c['score']})")


def cmd_audit(args):
    pdf = Path(args.pdf) if args.pdf else SAMPLES / "faktura.pdf"
    result = audit_pdf(pdf, use_llm=not args.no_llm)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\n{result['num_findings']} avvikelse(r), "
          f"needs_review={result['needs_review']}")


def main():
    p = argparse.ArgumentParser(prog="inspectiq")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("ingest", help="ingest PDFs into Qdrant")
    pi.add_argument("--pdf"); pi.add_argument("--type", default="dokument")
    pi.add_argument("--recreate", action="store_true",
                    help="drop and rebuild the collection first")
    pi.set_defaults(func=cmd_ingest)

    pa = sub.add_parser("ask", help="grounded Q&A over the documents")
    pa.add_argument("question")
    pa.add_argument("--type", help="restrict to a doc_type (besiktning/faktura)")
    pa.set_defaults(func=cmd_ask)

    pu = sub.add_parser("audit-invoice", help="audit an invoice for anomalies")
    pu.add_argument("--pdf"); pu.add_argument("--no-llm", action="store_true")
    pu.set_defaults(func=cmd_audit)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
