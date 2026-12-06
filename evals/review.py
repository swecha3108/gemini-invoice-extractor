"""Apply the review-flag rules to saved eval runs (no API calls).
Usage: python evals\\review.py <results file> [<results file> ...] [--verbose]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from extractor.validate import check_invoice  # noqa: E402


def review(path: Path, verbose: bool) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    label = data.get("dataset") or "invoices"
    errors = flagged = caught = false_alarms = 0
    missed = []
    for record in data["records"]:
        flags = check_invoice(record["extracted"])
        has_error = not record["fully_correct"]
        errors += has_error
        flagged += bool(flags)
        caught += has_error and bool(flags)
        false_alarms += (not has_error) and bool(flags)
        if has_error and not flags:
            missed.append(record["id"])
        if verbose:
            status = "WRONG" if has_error else "ok   "
            print(f"  {record['id']} {status} flags: {flags if flags else '-'}")
    return {"label": label, "total": len(data["records"]), "errors": errors,
            "flagged": flagged, "caught": caught, "missed": missed,
            "false_alarms": false_alarms}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    rows = []
    for name in args.files:
        if args.verbose:
            print(name)
        rows.append(review(Path(name), args.verbose))

    print(f"\n{'dataset':<24}{'invoices':<10}{'wrong':<7}{'flagged':<9}"
          f"{'wrong+flagged':<15}{'wrong, missed':<15}{'flagged, correct'}")
    for r in rows:
        print(f"{r['label']:<24}{r['total']:<10}{r['errors']:<7}{r['flagged']:<9}"
              f"{r['caught']:<15}{len(r['missed']):<15}{r['false_alarms']}")
        if r["missed"]:
            print(f"   wrong but not flagged: {r['missed']}")