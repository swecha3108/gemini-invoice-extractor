import copy

from extractor.validate import check_invoice

GOOD = {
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


def with_change(**changes):
    inv = copy.deepcopy(GOOD)
    inv.update(changes)
    return check_invoice(inv)


def test_clean_invoice_has_no_flags():
    assert check_invoice(GOOD) == []


def test_wrong_total_is_flagged():
    assert any("does not equal the total" in f for f in with_change(total=30.0))


def test_subtotal_mismatch_is_flagged():
    assert any("do not add up to the subtotal" in f for f in with_change(subtotal=99.0))


def test_ambiguous_date_is_flagged():
    assert any("ambiguous date" in f for f in with_change(invoice_date="2025-03-04"))


def test_same_day_and_month_is_not_ambiguous():
    assert with_change(invoice_date="2025-04-04") == []


def test_invalid_date_is_flagged():
    assert any("not a valid" in f for f in with_change(invoice_date="2025-14-03"))


def test_lookalike_invoice_number_is_flagged():
    assert any("look like digits" in f for f in with_change(invoice_number="INV-Z0OI1S"))


def test_ordinary_invoice_numbers_are_not_flagged():
    for number in ["INV-1001", "BL/2024/242", "2024-0559"]:
        assert with_change(invoice_number=number) == []