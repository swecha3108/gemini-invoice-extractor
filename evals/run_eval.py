"""Run the extractor on every invoice and score it field by field."""
import argparse
import json
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from evals.scoring import (  # noqa: E402
    ALL_FIELDS, invoice_fully_correct, score_invoice)
from extractor.extract import DEFAULT_MODEL, extract_invoice  # noqa: E402

DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "evals" / "results"
PAUSE_SECONDS = 2


def main(model: str, dataset: str, limit: int | None, ids: list[str] | None):
    invoice_dir = DATA_DIR / dataset
    pdfs = sorted(invoice_dir.glob("inv_*.pdf"))
    if ids:
        pdfs = [p for p in pdfs if p.stem in ids]
    if limit:
        pdfs = pdfs[:limit]
    print(f"Model: {model}   dataset: {dataset}   invoices: {len(pdfs)}")

    field_stats = {f: [0, 0] for f in ALL_FIELDS}       # [correct, total]
    currency_stats = defaultdict(lambda: [0, 0])        # [fully correct, total]
    records, errors, mismatches = [], [], []
    latencies, tokens = [], []

    for pdf in pdfs:
        truth = json.loads(pdf.with_suffix(".json").read_text(encoding="utf-8"))
        out = extract_invoice(pdf, model)
        if out["error"]:
            print(f"{pdf.stem}: ERROR {out['error'][:90]}")
            errors.append({"id": pdf.stem, "error": out["error"]})
            continue

        header, items, problems = score_invoice(truth, out["invoice"])
        for field, ok in header.items():
            field_stats[field][1] += 1
            field_stats[field][0] += 1 if ok else 0
        for field, values in items.items():
            field_stats[field][1] += len(values)
            field_stats[field][0] += sum(values)

        full = invoice_fully_correct(header, items)
        currency_stats[truth["currency"]][1] += 1
        currency_stats[truth["currency"]][0] += 1 if full else 0
        if out["latency_s"]:
            latencies.append(out["latency_s"])
        if out["tokens"]:
            tokens.append(out["tokens"])
        for problem in problems:
            mismatches.append(f"{pdf.stem} ({truth['currency']}): {problem}")

        print(f"{pdf.stem}: {'OK ' if full else 'MISS'} {truth['currency']}  "
              f"{out['latency_s']}s  {len(problems)} problem(s)")
        records.append({"id": pdf.stem, "currency": truth["currency"],
                        "fully_correct": full, "problems": problems,
                        "latency_s": out["latency_s"], "tokens": out["tokens"],
                        "extracted": out["invoice"]})
        time.sleep(PAUSE_SECONDS)

    scored = len(records)
    print("\n" + "=" * 52)
    print(f"Model: {model}   dataset: {dataset}")
    if scored:
        fully = sum(1 for r in records if r["fully_correct"])
        print(f"Invoices fully correct: {fully}/{scored} = {100 * fully / scored:.0f}%")
        print("\nField accuracy:")
        for field in ALL_FIELDS:
            correct, total = field_stats[field]
            if total:
                print(f"  {field:<18}{correct}/{total}  {100 * correct / total:.0f}%")
        print("\nBy currency (invoices fully correct):")
        for currency in sorted(currency_stats):
            correct, total = currency_stats[currency]
            print(f"  {currency}  {correct}/{total}")
        if latencies:
            print(f"\nAverage latency: {sum(latencies) / len(latencies):.1f}s")
        if tokens:
            print(f"Average tokens per invoice: {sum(tokens) / len(tokens):.0f}")
    if errors:
        print(f"\nErrors (not scored): {len(errors)} -> {[e['id'] for e in errors]}")
    if mismatches:
        print("\nMismatches:")
        for line in mismatches[:40]:
            print("  " + line)
        if len(mismatches) > 40:
            print(f"  ... and {len(mismatches) - 40} more (see the saved file)")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_model = model.replace("/", "_")
    out_path = RESULTS_DIR / f"run_{dataset}_{safe_model}_{datetime.now():%Y%m%d_%H%M%S}.json"
    out_path.write_text(json.dumps(
        {"model": model, "dataset": dataset, "records": records, "errors": errors,
         "field_stats": field_stats}, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved details to {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--dataset", default="invoices",
                        help="folder under data/: invoices (clean) or invoices_scanned")
    parser.add_argument("--limit", type=int, default=None, help="only the first N invoices")
    parser.add_argument("--ids", nargs="*", help="e.g. inv_001 inv_005")
    args = parser.parse_args()
    main(args.model, args.dataset, args.limit, args.ids)