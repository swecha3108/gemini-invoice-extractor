import random
from datetime import date

from extractor.generate_invoices import make_invoice
from extractor.schema import Invoice


def test_totals_are_consistent():
    rng = random.Random(1)
    for _ in range(50):
        truth, _, _ = make_invoice(rng)
        invoice = Invoice(**truth)
        assert abs(sum(li.amount for li in invoice.line_items) - invoice.subtotal) < 0.01
        assert abs(invoice.subtotal + invoice.tax - invoice.total) < 0.01
        date.fromisoformat(invoice.invoice_date)


def test_same_seed_gives_same_invoice():
    first = make_invoice(random.Random(7))[0]
    second = make_invoice(random.Random(7))[0]
    assert first == second