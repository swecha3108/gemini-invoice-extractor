"""Field-level scoring of an extracted invoice against its ground truth."""

HEADER_FIELDS = ["vendor_name", "invoice_number", "invoice_date", "currency",
                 "subtotal", "tax", "total", "line_item_count"]
ITEM_FIELDS = ["item_description", "item_quantity", "item_unit_price", "item_amount"]
ALL_FIELDS = HEADER_FIELDS + ITEM_FIELDS


def norm(text) -> str:
    return " ".join(str(text).split()).lower()


def num_ok(actual, expected) -> bool:
    try:
        return abs(float(actual) - float(expected)) < 0.01
    except (TypeError, ValueError):
        return False


def score_invoice(truth: dict, got: dict):
    """Return (header_checks, item_checks, problems).

    header_checks: field -> bool
    item_checks:   field -> list of bool (one entry per ground-truth line item)
    problems:      human-readable list of mismatches
    """
    header: dict[str, bool] = {}
    problems: list[str] = []

    def check(field, ok, expected, actual):
        header[field] = ok
        if not ok:
            problems.append(f"{field}: expected {expected!r}, got {actual!r}")

    check("vendor_name", norm(got["vendor_name"]) == norm(truth["vendor_name"]),
          truth["vendor_name"], got["vendor_name"])
    check("invoice_number", got["invoice_number"].strip() == truth["invoice_number"],
          truth["invoice_number"], got["invoice_number"])
    check("invoice_date", got["invoice_date"].strip() == truth["invoice_date"],
          truth["invoice_date"], got["invoice_date"])
    check("currency", got["currency"].strip().upper() == truth["currency"],
          truth["currency"], got["currency"])
    for field in ("subtotal", "tax", "total"):
        check(field, num_ok(got[field], truth[field]), truth[field], got[field])
    check("line_item_count", len(got["line_items"]) == len(truth["line_items"]),
          len(truth["line_items"]), len(got["line_items"]))

    items: dict[str, list[bool]] = {f: [] for f in ITEM_FIELDS}
    got_by_description = {norm(i["description"]): i for i in got["line_items"]}
    for expected_item in truth["line_items"]:
        found = got_by_description.get(norm(expected_item["description"]))
        if found is None:
            for field in ITEM_FIELDS:
                items[field].append(False)
            problems.append(f"line item missing or renamed: {expected_item['description']!r}")
            continue
        items["item_description"].append(True)
        for field, key in (("item_quantity", "quantity"),
                           ("item_unit_price", "unit_price"),
                           ("item_amount", "amount")):
            ok = num_ok(found[key], expected_item[key])
            items[field].append(ok)
            if not ok:
                problems.append(f"{expected_item['description']!r} {key}: "
                                f"expected {expected_item[key]}, got {found[key]}")
    return header, items, problems


def invoice_fully_correct(header: dict, items: dict) -> bool:
    return all(header.values()) and all(all(values) for values in items.values())