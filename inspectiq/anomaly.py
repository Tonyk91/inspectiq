"""Invoice anomaly auditor.

Parses a Swedish invoice PDF into structured line items + totals, then runs
deterministic checks for cost irregularities. The arithmetic checks are the
trustworthy core (no model needed); an optional Claude pass adds semantic
judgement. Every finding is a gate.Finding with needs_review=True.
"""
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

import pdfplumber

from .config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL
from .gate import Finding

MONEY = r"\d[\d ]*[.,]\d{2}"
UNITS = r"st|tim|h|post|m|m2|kg|l|kr"

LINE_RE = re.compile(
    rf"^(?P<desc>.+?)\s+(?P<qty>\d+)\s+(?P<unit>{UNITS})\s+"
    rf"(?P<price>{MONEY})\s+(?P<amount>{MONEY})$"
)


def _money(s: str) -> float:
    return float(s.replace(" ", "").replace(",", "."))


@dataclass
class LineItem:
    description: str
    qty: float
    unit: str
    unit_price: float
    amount: float


@dataclass
class Invoice:
    source: str
    line_items: list[LineItem] = field(default_factory=list)
    net: float | None = None
    vat_rate: float | None = None
    vat_amount: float | None = None
    total: float | None = None
    fields: dict = field(default_factory=dict)


def parse_invoice(pdf_path: Path) -> Invoice:
    with pdfplumber.open(pdf_path) as pdf:
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)

    inv = Invoice(source=pdf_path.name)
    for raw in text.splitlines():
        line = raw.strip()
        m = LINE_RE.match(line)
        if m and "belopp" not in line.lower():
            inv.line_items.append(LineItem(
                description=m.group("desc").strip(),
                qty=float(m.group("qty")),
                unit=m.group("unit"),
                unit_price=_money(m.group("price")),
                amount=_money(m.group("amount")),
            ))

    if (m := re.search(rf"Nettobelopp[:\s]+({MONEY})", text)):
        inv.net = _money(m.group(1))
    if (m := re.search(rf"Moms\s*(\d+)\s*%[:\s]+({MONEY})", text)):
        inv.vat_rate = float(m.group(1))
        inv.vat_amount = _money(m.group(2))
    if (m := re.search(rf"Att betala[^\d]*({MONEY})", text)):
        inv.total = _money(m.group(1))

    inv.fields = {
        "org_nr": bool(re.search(r"\b\d{6}-\d{4}\b", text)),
        "moms_reg": bool(re.search(r"\bSE\d{12}\b", text)),
        "fakturanr": bool(re.search(r"[Ff]akturanr", text)),
        "forfallodatum": bool(re.search(r"[Ff]örfallodatum", text)),
        "bankgiro_eller_ocr": bool(re.search(r"[Bb]ankgiro|OCR", text)),
    }
    return inv


def audit(inv: Invoice, tol: float = 0.01) -> list[Finding]:
    findings: list[Finding] = []

    # 1) per-line arithmetic: qty * unit_price == amount
    for li in inv.line_items:
        expected = round(li.qty * li.unit_price, 2)
        if abs(expected - li.amount) > tol:
            findings.append(Finding(
                "RAD_MATTE", "medel",
                f"Radbelopp stämmer ej: {li.qty} x {li.unit_price:.2f} = "
                f"{expected:.2f}, men angivet {li.amount:.2f}.",
                evidence=li.description,
            ))

    # 2) duplicate lines (same description + amount)
    seen: dict[tuple, int] = {}
    for li in inv.line_items:
        key = (li.description.lower(), li.amount)
        seen[key] = seen.get(key, 0) + 1
    for (desc, amount), n in seen.items():
        if n > 1:
            findings.append(Finding(
                "DUBBLETT", "hög",
                f"Möjlig dubblettdebitering: raden förekommer {n} gånger "
                f"({amount:.2f} kr/styck).",
                evidence=desc,
            ))

    # 3) line-item sum vs stated net
    if inv.net is not None and inv.line_items:
        line_sum = round(sum(li.amount for li in inv.line_items), 2)
        if abs(line_sum - inv.net) > tol:
            findings.append(Finding(
                "NETTO_SUMMA", "medel",
                f"Summan av rader ({line_sum:.2f}) matchar ej angivet "
                f"nettobelopp ({inv.net:.2f}).",
                detail={"radsumma": line_sum, "angivet_netto": inv.net},
            ))

    # 4) VAT correctness
    if inv.net is not None and inv.vat_rate and inv.vat_amount is not None:
        expected_vat = round(inv.net * inv.vat_rate / 100, 2)
        if abs(expected_vat - inv.vat_amount) > tol:
            findings.append(Finding(
                "MOMS_FEL", "hög",
                f"Moms felaktig: {inv.vat_rate:.0f}% av {inv.net:.2f} = "
                f"{expected_vat:.2f}, men angivet {inv.vat_amount:.2f}.",
                detail={"forvantad_moms": expected_vat,
                        "angiven_moms": inv.vat_amount},
            ))

    # 5) total correctness
    if inv.net is not None and inv.vat_amount is not None and inv.total is not None:
        expected_total = round(inv.net + inv.vat_amount, 2)
        if abs(expected_total - inv.total) > tol:
            findings.append(Finding(
                "TOTAL_FEL", "hög",
                f"Totalsumma felaktig: netto {inv.net:.2f} + moms "
                f"{inv.vat_amount:.2f} = {expected_total:.2f}, men angivet "
                f"{inv.total:.2f}.",
                detail={"forvantad_total": expected_total,
                        "angiven_total": inv.total},
            ))

    # 6) required fields
    missing = [k for k, present in inv.fields.items() if not present]
    if missing:
        findings.append(Finding(
            "SAKNAT_FALT", "låg",
            f"Obligatoriska/förväntade fält saknas: {', '.join(missing)}.",
            detail={"saknas": missing},
        ))

    return findings


def audit_semantic(inv: Invoice) -> list[Finding]:
    """Optional Claude pass for irregularities arithmetic can't see (vague
    descriptions, charges unrelated to the job, etc.). No-op without a key."""
    if not ANTHROPIC_API_KEY:
        return []
    import anthropic
    items = "\n".join(
        f"- {li.description} | {li.qty} {li.unit} x {li.unit_price:.2f} = "
        f"{li.amount:.2f}" for li in inv.line_items
    )
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    msg = client.messages.create(
        model=ANTHROPIC_MODEL, max_tokens=500,
        system=("Du granskar en hantverksfaktura för ett fastighetsbolag. "
                "Lyft endast SEMANTISKA avvikelser (vaga poster, debiteringar "
                "som inte hör till jobbet, orimliga priser). Ignorera ren "
                "räknefel. Svara med en kort punktlista, eller 'Inga' om inget."),
        messages=[{"role": "user", "content": f"Fakturarader:\n{items}"}],
    )
    text = "".join(b.text for b in msg.content if b.type == "text").strip()
    if not text or text.lower().startswith("inga"):
        return []
    return [Finding("SEMANTISK", "låg", "LLM-granskning flaggade poster för "
                    "manuell bedömning.", evidence=text)]


def audit_pdf(pdf_path: Path, use_llm: bool = True) -> dict:
    inv = parse_invoice(pdf_path)
    findings = audit(inv)
    if use_llm:
        findings += audit_semantic(inv)
    return {
        "invoice": {
            "source": inv.source,
            "net": inv.net, "vat_rate": inv.vat_rate,
            "vat_amount": inv.vat_amount, "total": inv.total,
            "line_items": [asdict(li) for li in inv.line_items],
            "fields": inv.fields,
        },
        "findings": [asdict(f) for f in findings],
        "needs_review": any(f.needs_review for f in findings),
        "num_findings": len(findings),
    }
