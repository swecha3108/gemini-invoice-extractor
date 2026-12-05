"""Generate synthetic invoice PDFs together with their ground-truth JSON."""
import argparse
import json
import random
from datetime import date
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from extractor.schema import Invoice

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "invoices"

VENDORS = [
    "Northwind Office Supply", "Brightline Logistics GmbH", "Harbor & Finch Ltd",
    "Summit Industrial Parts", "Lumen Print Studio", "Cedar Valley Foods",
    "Orbit Cloud Services", "Kestrel Safety Equipment", "Blue Mesa Consulting",
    "Tandem Packaging Co",
]
ITEMS = [
    "A4 copy paper, 500 sheets", "Ergonomic office chair", "Standing desk frame",
    "Laser printer toner cartridge", "Safety helmet, class E", "Pallet wrap, 20 inch",
    "Cloud hosting, monthly plan", "Consulting hours, senior analyst",
    "Cardboard shipping box, large", "Whiteboard markers, set of 12",
    "LED desk lamp", "USB-C docking station", "Industrial gloves, pair",
    "Business cards, box of 500", "Network cable, 10 m", "Packing tape, 6 rolls",
    "Coffee beans, 1 kg", "Fire extinguisher, 2 kg", "Training workshop seat",
    "Data backup subscription",
]
TAX_RATES = [0.0, 0.05, 0.08, 0.10, 0.20]
CURRENCIES = ["USD", "EUR", "GBP"]

STYLES = [
    {"align": "left", "title": "INVOICE",
     "cols": ["Description", "Qty", "Unit Price", "Amount"],
     "labels": ["Subtotal", "Tax", "Total"]},
    {"align": "center", "title": "TAX INVOICE",
     "cols": ["Item", "Qty", "Rate", "Total"],
     "labels": ["Net", "VAT", "Amount Due"]},
    {"align": "box", "title": "Invoice",
     "cols": ["Details", "Units", "Price", "Line Total"],
     "labels": ["Subtotal", "Sales Tax", "Balance Due"]},
]


def money(value: float, currency: str) -> str:
    if currency == "USD":
        return f"${value:,.2f}"
    if currency == "GBP":
        return f"\u00a3{value:,.2f}"
    text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} EUR"


def format_date(d: date, currency: str, rng: random.Random) -> str:
    if currency == "USD":
        return rng.choice([d.strftime("%m/%d/%Y"), d.strftime("%B %d, %Y")])
    return rng.choice([d.strftime("%d.%m.%Y"), d.strftime("%d %b %Y")])


def make_invoice(rng: random.Random):
    """Return (ground_truth_dict, printed_date, tax_rate)."""
    currency = rng.choice(CURRENCIES)
    d = date(rng.choice([2024, 2025]), rng.randint(1, 12), rng.randint(13, 28))
    number = rng.choice([
        f"INV-{rng.randint(1000, 9999)}",
        f"{d.year}-{rng.randint(100, 999):04d}",
        f"BL/{d.year}/{rng.randint(100, 999)}",
    ])

    items = []
    for description in rng.sample(ITEMS, rng.randint(1, 8)):
        quantity = rng.randint(1, 20)
        unit_price = round(rng.uniform(5, 500), 2)
        items.append({
            "description": description,
            "quantity": float(quantity),
            "unit_price": unit_price,
            "amount": round(quantity * unit_price, 2),
        })

    rate = rng.choice(TAX_RATES)
    subtotal = round(sum(i["amount"] for i in items), 2)
    tax = round(subtotal * rate, 2)
    truth = {
        "vendor_name": rng.choice(VENDORS),
        "invoice_number": number,
        "invoice_date": d.isoformat(),
        "currency": currency,
        "line_items": items,
        "subtotal": subtotal,
        "tax": tax,
        "total": round(subtotal + tax, 2),
    }
    return truth, format_date(d, currency, rng), rate


def draw_pdf(inv: dict, printed_date: str, rate: float, style: dict, path: Path):
    c = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    width, height = A4
    cur = inv["currency"]
    y = height - 60

    if style["align"] == "center":
        c.setFont("Helvetica-Bold", 20)
        c.drawCentredString(width / 2, y, inv["vendor_name"])
        c.setFont("Helvetica", 12)
        c.drawCentredString(width / 2, y - 22, style["title"])
        c.setFont("Helvetica", 10)
        c.drawCentredString(width / 2, y - 42,
                            f"Invoice No: {inv['invoice_number']}    Date: {printed_date}")
        y -= 90
    elif style["align"] == "box":
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y, inv["vendor_name"])
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y - 30, style["title"])
        c.setFont("Helvetica", 10)
        c.rect(380, y - 40, 165, 55)
        c.drawString(388, y + 3, f"Invoice: {inv['invoice_number']}")
        c.drawString(388, y - 14, f"Issued: {printed_date}")
        y -= 80
    else:
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y, inv["vendor_name"])
        c.setFont("Helvetica-Bold", 20)
        c.drawRightString(545, y, style["title"])
        c.setFont("Helvetica", 10)
        c.drawString(50, y - 20, f"Invoice No: {inv['invoice_number']}")
        c.drawString(50, y - 34, f"Date: {printed_date}")
        y -= 70

    cols = style["cols"]
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, cols[0])
    c.drawRightString(340, y, cols[1])
    c.drawRightString(440, y, cols[2])
    c.drawRightString(545, y, cols[3])
    c.line(50, y - 5, 545, y - 5)
    y -= 22

    c.setFont("Helvetica", 10)
    for item in inv["line_items"]:
        c.drawString(50, y, item["description"])
        c.drawRightString(340, y, str(int(item["quantity"])))
        c.drawRightString(440, y, money(item["unit_price"], cur))
        c.drawRightString(545, y, money(item["amount"], cur))
        y -= 18
    c.line(50, y + 8, 545, y + 8)
    y -= 12

    labels = style["labels"]
    rows = [
        (labels[0], inv["subtotal"]),
        (f"{labels[1]} ({int(round(rate * 100))}%)", inv["tax"]),
        (labels[2], inv["total"]),
    ]
    for i, (label, value) in enumerate(rows):
        c.setFont("Helvetica-Bold" if i == 2 else "Helvetica", 10)
        c.drawRightString(440, y, label)
        c.drawRightString(545, y, money(value, cur))
        y -= 18

    c.setFont("Helvetica", 8)
    c.drawString(50, 50, "Payment due within 30 days. Thank you for your business.")
    c.save()


def main(count: int, seed: int):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    for index in range(1, count + 1):
        truth, printed_date, rate = make_invoice(rng)
        Invoice(**truth)  # fail early if the ground truth does not match the schema
        style = STYLES[(index - 1) % len(STYLES)]
        stem = f"inv_{index:03d}"
        draw_pdf(truth, printed_date, rate, style, OUT_DIR / f"{stem}.pdf")
        (OUT_DIR / f"{stem}.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
        print(f"{stem}: {truth['vendor_name']} | {truth['currency']} | "
              f"{len(truth['line_items'])} items | total {truth['total']}")
    print(f"\nWrote {count} invoices to {OUT_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    main(args.count, args.seed)