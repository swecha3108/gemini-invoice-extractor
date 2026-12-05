import pytest
from pydantic import ValidationError

from extractor.schema import Invoice

VALID = {
    "vendor_name": "Acme Supplies Ltd",
    "invoice_number": "INV-1001",
    "invoice_date": "2025-03-14",
    "currency": "USD",
    "line_items": [
        {"description": "Widget", "quantity": 2, "unit_price": 10.0, "amount": 20.0},
    ],
    "subtotal": 20.0,
    "tax": 2.0,
    "total": 22.0,
}


def test_valid_invoice_parses():
    invoice = Invoice(**VALID)
    assert invoice.total == 22.0
    assert invoice.line_items[0].description == "Widget"


def test_missing_field_is_rejected():
    broken = {k: v for k, v in VALID.items() if k != "total"}
    with pytest.raises(ValidationError):
        Invoice(**broken)


def test_wrong_type_is_rejected():
    broken = {**VALID, "total": "not a number"}
    with pytest.raises(ValidationError):
        Invoice(**broken)