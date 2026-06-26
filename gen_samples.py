#!/usr/bin/env python3
"""Generate realistic synthetic Swedish sample documents for InspectIQ.

Outputs two PDFs into samples/:
  - besiktningsprotokoll.pdf : a multi-page property inspection report
  - faktura.pdf              : a supplier invoice with planted anomalies

The invoice intentionally contains irregularities (a duplicate line, a wrong
VAT amount, and a total that doesn't match the line items) so the anomaly
auditor has something real to catch. See ANOMALIES below.
"""
from pathlib import Path
from fpdf import FPDF

OUT = Path(__file__).parent / "samples"
OUT.mkdir(exist_ok=True)

DARK = (26, 26, 26)
GREY = (90, 90, 90)
BLUE = (40, 70, 120)
RULE = (210, 210, 210)


def san(s: str) -> str:
    return s.encode("latin-1", "replace").decode("latin-1")


# --------------------------------------------------------------------------
# 1) Besiktningsprotokoll (inspection report) - multi page
# --------------------------------------------------------------------------
class Report(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(*GREY)
        self.cell(0, 5, san("Besiktningsprotokoll - Brf Almgården, Hökvägen 12, Stockholm"),
                  align="L")
        self.cell(0, 5, san(f"Sida {self.page_no()}"), align="R", ln=1)
        self.set_draw_color(*RULE)
        self.line(15, 18, 195, 18)
        self.ln(6)

    def h1(self, t):
        self.set_font("Helvetica", "B", 15); self.set_text_color(*DARK)
        self.multi_cell(0, 7, san(t)); self.ln(1)

    def h2(self, t):
        self.ln(2); self.set_font("Helvetica", "B", 11); self.set_text_color(*BLUE)
        self.cell(0, 6, san(t), ln=1)
        self.set_draw_color(*RULE); y = self.get_y(); self.line(15, y, 195, y); self.ln(2)

    def p(self, t):
        self.set_font("Helvetica", "", 10); self.set_text_color(*DARK)
        self.multi_cell(0, 5.2, san(t)); self.ln(1)

    def kv(self, k, v):
        self.set_x(15)
        self.set_font("Helvetica", "B", 10); self.set_text_color(*DARK)
        self.cell(45, 5.2, san(k))
        self.set_font("Helvetica", "", 10)
        self.multi_cell(135, 5.2, san(v))


r = Report(format="A4")
r.set_auto_page_break(True, margin=18)
r.set_margins(15, 22, 15)
r.add_page()

r.h1("Besiktningsprotokoll - Statusbesiktning")
r.kv("Fastighet:", "Brf Almgården, Hökvägen 12, 121 45 Stockholm")
r.kv("Fastighetsbeteckning:", "Hökstenen 4")
r.kv("Besiktningsdatum:", "2026-05-14")
r.kv("Besiktningsman:", "Anders Sjögren, SBR-godkänd besiktningsman")
r.kv("Uppdragsgivare:", "Odevo Fastighetsförvaltning AB")
r.kv("Byggår:", "1974, stambyte utfört 2003")
r.ln(2)
r.p("Besiktningen omfattar en okulär statusbesiktning av byggnadens allmänna "
    "utrymmen, tak, fasad samt installationer. Syftet är att identifiera "
    "underhållsbehov och brister med betydelse för fastighetens skick. "
    "Anmärkningar graderas enligt skala A (akut), B (åtgärdas inom 12 mån) "
    "och C (planerat underhåll).")

r.h2("1. Tak och vind")
r.p("Yttertaket utgörs av betongpannor lagda 2003. Vid inspektion noterades "
    "tre spruckna takpannor på norra takfallet samt begynnande mosspåväxt. "
    "Plåtdetaljer kring skorsten visar ytlig korrosion.")
r.p("Anmärkning 1.1 (B): Tre spruckna takpannor norra takfallet - byts för "
    "att undvika fuktinträngning. Bedömd åtgärdskostnad 12 000 kr.")
r.p("Anmärkning 1.2 (A): Hängränna nordöstra hörnet är lös och lutar fel; "
    "vatten leds mot fasad. Risk för fuktskada. Åtgärdas omgående. "
    "Bedömd åtgärdskostnad 8 000 kr.")

r.h2("2. Fasad och fönster")
r.p("Putsfasaden är i huvudsak i gott skick. Sprickbildning konstaterades "
    "under två fönster på söderfasaden, plan 3. Fönster är original från "
    "1974 med isolerglas; flera har bristfällig tätning och kondens mellan "
    "glasen.")
r.p("Anmärkning 2.1 (C): Successivt fönsterbyte rekommenderas inom 5 år av "
    "energiskäl. Bedömd åtgärdskostnad 480 000 kr för samtliga 24 fönster.")

r.add_page()
r.h2("3. Trapphus och allmänna utrymmen")
r.p("Trapphusen är välstädade. Belysning i källargång saknar funktion på "
    "två punkter. Branddörr mot soprum i källarplan stänger inte automatiskt "
    "- dörrstängare ur funktion.")
r.p("Anmärkning 3.1 (A): Branddörr till soprum stänger ej. Brandcellsgräns "
    "bruten. Åtgärdas omgående av brandsäkerhetsskäl. Bedömd "
    "åtgärdskostnad 4 500 kr.")
r.p("Anmärkning 3.2 (C): Byt trasiga armaturer i källargång. Bedömd "
    "åtgärdskostnad 3 000 kr.")

r.h2("4. VVS och värme")
r.p("Undercentral för fjärrvärme är från 2003 och fungerar. Mindre läckage "
    "noterades vid avstängningsventil i undercentralen. Tappvattenledningar "
    "av koppar, inga synliga brister. Avloppsstammar relinade 2018.")
r.p("Anmärkning 4.1 (B): Droppande avstängningsventil i undercentral byts. "
    "Bedömd åtgärdskostnad 2 500 kr.")

r.h2("5. El och installationer")
r.p("Elcentral i källare moderniserad 2015 med jordfelsbrytare. Inga "
    "anmärkningar på elinstallationen. Laddstolpar för elbil saknas i "
    "garaget; styrelsen har uttryckt önskemål inför framtida installation.")

r.h2("6. Sammanfattning och prioritering")
r.p("Fastigheten är i åldersmässigt normalt skick. Två akuta anmärkningar "
    "(1.2 och 3.1) bör åtgärdas omgående. Total bedömd åtgärdskostnad för "
    "samtliga anmärkningar uppgår till cirka 510 000 kr, varav den största "
    "posten är det rekommenderade fönsterbytet.")
r.kv("Akuta (A):", "Anmärkning 1.2, 3.1")
r.kv("Inom 12 mån (B):", "Anmärkning 1.1, 4.1")
r.kv("Planerat (C):", "Anmärkning 2.1, 3.2")

r.output(str(OUT / "besiktningsprotokoll.pdf"))


# --------------------------------------------------------------------------
# 2) Faktura (invoice) - with planted anomalies
# --------------------------------------------------------------------------
# ANOMALIES planted (ground truth for the auditor / eval):
#   A) Duplicate line: "Felsökning hängränna" appears twice (rows 2 and 5).
#   B) VAT error: stated moms (25%) does not equal 25% of net subtotal.
#   C) Total mismatch: stated total != net + stated moms.
class Invoice(FPDF):
    def h1(self, t):
        self.set_font("Helvetica", "B", 16); self.set_text_color(*DARK)
        self.cell(0, 9, san(t), ln=1)

    def small(self, t, bold=False):
        self.set_font("Helvetica", "B" if bold else "", 9); self.set_text_color(*DARK)
        self.cell(0, 4.6, san(t), ln=1)


inv = Invoice(format="A4")
inv.set_auto_page_break(True, margin=18)
inv.set_margins(15, 18, 15)
inv.add_page()

inv.h1("FAKTURA")
inv.ln(1)
inv.set_font("Helvetica", "", 9); inv.set_text_color(*GREY)
inv.cell(0, 4.6, san("Nordfasad Bygg & Tak AB  -  Industrivägen 8, 162 68 Vällingby"), ln=1)
inv.cell(0, 4.6, san("Org.nr: 556812-3344  -  Momsreg.nr: SE556812334401  -  Godkänd för F-skatt"), ln=1)
inv.ln(3)

# meta two columns
y0 = inv.get_y()
inv.small("Fakturamottagare:", bold=True)
inv.small("Brf Almgården")
inv.small("c/o Odevo Fastighetsförvaltning AB")
inv.small("Box 1122, 121 45 Stockholm")
inv.set_xy(120, y0)
inv.small("Fakturanr:        2026-04417"); inv.set_x(120)
inv.small("Fakturadatum:  2026-05-22"); inv.set_x(120)
inv.small("Förfallodatum:  2026-06-21"); inv.set_x(120)
inv.small("Betalningsvillkor: 30 dagar"); inv.set_x(120)
inv.small("Vår referens:    Mikael Strand")
inv.ln(4)

# line items table
rows = [
    # (beskrivning, antal, enhet, a-pris, belopp)
    ("Byte av tre spruckna takpannor, norra takfallet", 3, "st", 1200.00, 3600.00),
    ("Felsökning och justering hängränna nordöstra hörn", 4, "tim", 750.00, 3000.00),
    ("Material: takpannor och fästen", 1, "post", 1850.00, 1850.00),
    ("Omläggning hängränna inkl. infästning", 6, "tim", 750.00, 4500.00),
    ("Felsökning och justering hängränna nordöstra hörn", 4, "tim", 750.00, 3000.00),  # DUP of row 2
    ("Bortforsling och deponi", 1, "post", 1100.00, 1100.00),
]
net = sum(r[4] for r in rows)            # = 17050.00
stated_moms = 4600.00                     # ANOMALY B: 25% of 17050 = 4262.50, not 4600
stated_total = 22000.00                   # ANOMALY C: 17050 + 4600 = 21650, not 22000

# header row
inv.set_fill_color(40, 70, 120); inv.set_text_color(255, 255, 255)
inv.set_font("Helvetica", "B", 8.5)
inv.cell(95, 6, san("Beskrivning"), fill=True)
inv.cell(15, 6, san("Antal"), align="R", fill=True)
inv.cell(15, 6, san("Enhet"), align="C", fill=True)
inv.cell(25, 6, san("À-pris"), align="R", fill=True)
inv.cell(30, 6, san("Belopp"), align="R", fill=True, ln=1)

inv.set_text_color(*DARK); inv.set_font("Helvetica", "", 8.5)
fill = False
for desc, qty, unit, price, amount in rows:
    inv.set_fill_color(244, 246, 250)
    inv.cell(95, 6, san(desc), fill=fill)
    inv.cell(15, 6, san(f"{qty}"), align="R", fill=fill)
    inv.cell(15, 6, san(unit), align="C", fill=fill)
    inv.cell(25, 6, san(f"{price:,.2f}".replace(",", " ")), align="R", fill=fill)
    inv.cell(30, 6, san(f"{amount:,.2f}".replace(",", " ")), align="R", fill=fill, ln=1)
    fill = not fill

inv.ln(2)
def total_row(label, value, bold=False):
    inv.set_font("Helvetica", "B" if bold else "", 9)
    inv.cell(150, 6, san(label), align="R")
    inv.cell(30, 6, san(f"{value:,.2f}".replace(",", " ")), align="R", ln=1)

total_row("Nettobelopp:", net)
total_row("Moms 25%:", stated_moms)
total_row("Att betala (SEK):", stated_total, bold=True)

inv.ln(6)
inv.set_font("Helvetica", "", 8.5); inv.set_text_color(*GREY)
inv.multi_cell(0, 4.4, san(
    "Betalning till Bankgiro 5544-1122. Ange fakturanummer som referens. "
    "Vid försenad betalning utgår dröjsmålsränta enligt räntelagen. "
    "Reklamation ska ske inom 8 dagar från fakturadatum."))

inv.output(str(OUT / "faktura.pdf"))

print("wrote samples/besiktningsprotokoll.pdf and samples/faktura.pdf")
print(f"  invoice ground truth: net={net:.2f} stated_moms={stated_moms:.2f} "
      f"correct_moms={net*0.25:.2f} stated_total={stated_total:.2f} "
      f"correct_total={net*1.25:.2f}")
