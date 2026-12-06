import random
from datetime import date

from extractor.generate_hard import harden
from extractor.generate_invoices import make_invoice
from extractor.schema import Invoice


def test_hardened_invoice_is_consistent():
    rng = random.Random(3)
    for _ in range(30):
        truth, _, rate = make_invoice(rng)
        harden(truth, rate, rng)
        invoice = Invoice(**truth)
        assert 14 <= len(invoice.line_items) <= 20
        assert abs(sum(i.amount for i in invoice.line_items) - invoice.subtotal) < 0.01
        assert abs(invoice.subtotal + invoice.tax - invoice.total) < 0.01
        assert date.fromisoformat(invoice.invoice_date).month != date.fromisoformat(invoice.invoice_date).day
        assert invoice.invoice_number.startswith("INV-")