import copy

from evals.scoring import invoice_fully_correct, score_invoice

TRUTH = {
    "vendor_name": "Acme Supplies Ltd",
    "invoice_number": "INV-1001",
    "invoice_date": "2025-03-14",
    "currency": "USD",
    "line_items": [
        {"description": "Widget", "quantity": 2.0, "unit_price": 10.0, "amount": 20.0},
        {"description": "Gadget", "quantity": 1.0, "unit_price": 5.5, "amount": 5.5},
    ],
    "subtotal": 25.5,
    "tax": 2.55,
    "total": 28.05,
}


def test_identical_invoice_is_fully_correct():
    header, items, problems = score_invoice(TRUTH, copy.deepcopy(TRUTH))
    assert invoice_fully_correct(header, items)
    assert problems == []


def test_wrong_date_is_reported():
    got = copy.deepcopy(TRUTH)
    got["invoice_date"] = "2025-14-03"
    header, items, problems = score_invoice(TRUTH, got)
    assert header["invoice_date"] is False
    assert not invoice_fully_correct(header, items)
    assert any("invoice_date" in p for p in problems)


def test_missing_line_item_fails_all_item_fields():
    got = copy.deepcopy(TRUTH)
    got["line_items"] = got["line_items"][:1]
    header, items, _ = score_invoice(TRUTH, got)
    assert header["line_item_count"] is False
    assert items["item_amount"] == [True, False]


def test_small_rounding_difference_is_accepted():
    got = copy.deepcopy(TRUTH)
    got["total"] = 28.054
    header, items, _ = score_invoice(TRUTH, got)
    assert header["total"] is True