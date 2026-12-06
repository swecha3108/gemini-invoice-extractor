"""Rule-based checks that decide whether an extracted invoice needs human review."""
import re
from datetime import date

LOOKALIKE_LETTERS = set("OIlBSZ")   # letters easily confused with the digits 0 1 1 8 5 2
KNOWN_CURRENCIES = {"USD", "EUR", "GBP"}
TOLERANCE = 0.011


def check_invoice(inv: dict) -> list[str]:
    """Return the reasons this invoice should be reviewed by a person.
    An empty list means no rule fired."""
    flags = []

    if not inv["line_items"]:
        flags.append("no line items extracted")

    for item in inv["line_items"]:
        if abs(item["quantity"] * item["unit_price"] - item["amount"]) > TOLERANCE:
            flags.append(f"line item does not add up: {item['description']}")

    if abs(sum(i["amount"] for i in inv["line_items"]) - inv["subtotal"]) > TOLERANCE:
        flags.append("line items do not add up to the subtotal")
    if abs(inv["subtotal"] + inv["tax"] - inv["total"]) > TOLERANCE:
        flags.append("subtotal plus tax does not equal the total")

    try:
        parsed = date.fromisoformat(inv["invoice_date"])
    except ValueError:
        flags.append("invoice date is not a valid YYYY-MM-DD date")
    else:
        if parsed.day <= 12 and parsed.day != parsed.month:
            flags.append("ambiguous date: day and month could be swapped")

    if inv["currency"] not in KNOWN_CURRENCIES:
        flags.append(f"unexpected currency: {inv['currency']}")

    body = re.split(r"[-/]", inv["invoice_number"], maxsplit=1)[-1]
    if any(ch in LOOKALIKE_LETTERS for ch in body):
        flags.append("invoice number has letters that look like digits (O, I, l, B, S, Z)")

    return flags