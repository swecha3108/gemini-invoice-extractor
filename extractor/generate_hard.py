"""Generate a harder invoice set (clean + scanned) with the same ground-truth format.

Harder on purpose:
  1. numeric dates where day and month are both <= 12 (USD = month first, others = day first)
  2. invoice numbers built from look-alike characters (O 0 I 1 l B 8 S 5 Z 2)
  3. long tables of 14-20 line items
"""
import argparse
import json
import random
import shutil
from datetime import date
from pathlib import Path

import pymupdf as fitz  # PyMuPDF
from PIL import Image

from extractor.generate_invoices import ITEMS, STYLES, draw_pdf, make_invoice
from extractor.make_scans import DPI, degrade
from extractor.schema import Invoice

ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "invoices_hard"
SCAN_DIR = ROOT / "data" / "invoices_hard_scanned"
CONFUSABLE = "O0I1lB8S5Z2"


def harden(truth: dict, rate: float, rng: random.Random) -> str:
    """Modify the ground truth in place and return the date string to print."""
    # 1. ambiguous numeric date
    while True:
        d = date(rng.choice([2024, 2025]), rng.randint(1, 12), rng.randint(1, 12))
        if d.month != d.day:
            break
    truth["invoice_date"] = d.isoformat()
    printed = d.strftime("%m/%d/%Y") if truth["currency"] == "USD" else d.strftime("%d/%m/%Y")

    # 2. look-alike characters in the invoice number
    truth["invoice_number"] = "INV-" + "".join(rng.choice(CONFUSABLE) for _ in range(6))

    # 3. long table
    target = rng.randint(14, 20)
    used = {item["description"] for item in truth["line_items"]}
    pool = [name for name in ITEMS if name not in used]
    rng.shuffle(pool)
    while len(truth["line_items"]) < target and pool:
        quantity = rng.randint(1, 20)
        unit_price = round(rng.uniform(5, 500), 2)
        truth["line_items"].append({
            "description": pool.pop(),
            "quantity": float(quantity),
            "unit_price": unit_price,
            "amount": round(quantity * unit_price, 2),
        })
    subtotal = round(sum(item["amount"] for item in truth["line_items"]), 2)
    tax = round(subtotal * rate, 2)
    truth["subtotal"], truth["tax"], truth["total"] = subtotal, tax, round(subtotal + tax, 2)
    return printed


def main(count: int, seed: int):
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    SCAN_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    for index in range(1, count + 1):
        truth, _, rate = make_invoice(rng)
        printed_date = harden(truth, rate, rng)
        Invoice(**truth)  # fail early if the ground truth does not match the schema

        stem = f"inv_{index:03d}"
        pdf_path = CLEAN_DIR / f"{stem}.pdf"
        draw_pdf(truth, printed_date, rate, STYLES[(index - 1) % len(STYLES)], pdf_path)
        json_text = json.dumps(truth, indent=2)
        (CLEAN_DIR / f"{stem}.json").write_text(json_text, encoding="utf-8")

        page = fitz.open(pdf_path)[0]
        pix = page.get_pixmap(dpi=DPI)
        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        degrade(image, rng).save(SCAN_DIR / f"{stem}.pdf", "PDF", resolution=float(DPI))
        shutil.copy(CLEAN_DIR / f"{stem}.json", SCAN_DIR / f"{stem}.json")

        print(f"{stem}: {truth['currency']} | {len(truth['line_items'])} items | "
              f"{truth['invoice_number']} | printed {printed_date} -> {truth['invoice_date']}")
    print(f"\nWrote {count} invoices to data\\invoices_hard and data\\invoices_hard_scanned")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=15)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()
    main(args.count, args.seed)