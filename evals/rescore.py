"""Re-score saved runs offline (no API calls): strict vs. I/l treated as equal.
Usage: python evals\\rescore.py --dataset invoices_hard --after 20261205_162000"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from evals.scoring import invoice_fully_correct, score_invoice  # noqa: E402

RESULTS = ROOT / "evals" / "results"


def fold(number: str) -> str:
    return number.replace("l", "I")  # lowercase L and capital i look identical in Helvetica


def score(truth: dict, got: dict, lenient: bool):
    if lenient:
        truth = {**truth, "invoice_number": fold(truth["invoice_number"])}
        got = {**got, "invoice_number": fold(got["invoice_number"])}
    header, items, _ = score_invoice(truth, got)
    return invoice_fully_correct(header, items), header["invoice_number"], header["invoice_date"]


parser = argparse.ArgumentParser()
parser.add_argument("--dataset", required=True)
parser.add_argument("--after", default="00000000_000000")
args = parser.parse_args()

stats = defaultdict(lambda: defaultdict(int))
for path in sorted(RESULTS.glob("run_*.json")):
    if path.stem[-15:] < args.after:
        continue
    data = json.loads(path.read_text(encoding="utf-8"))
    if (data.get("dataset") or "invoices") != args.dataset:
        continue
    model = data["model"]
    stats[model]["runs"] += 1
    for record in data["records"]:
        truth = json.loads((ROOT / "data" / args.dataset / f"{record['id']}.json")
                           .read_text(encoding="utf-8"))
        s_full, s_num, s_date = score(truth, record["extracted"], lenient=False)
        l_full, l_num, _ = score(truth, record["extracted"], lenient=True)
        stats[model]["n"] += 1
        stats[model]["strict_full"] += s_full
        stats[model]["lenient_full"] += l_full
        stats[model]["strict_num"] += s_num
        stats[model]["lenient_num"] += l_num
        stats[model]["date"] += s_date

names = sorted(stats)
print(f"Dataset: {args.dataset}   (runs after {args.after})\n")
print(f"{'':<34}" + "".join(f"{n:<26}" for n in names))


def row(label, key):
    cells = ""
    for n in names:
        s = stats[n]
        cells += f"{s[key]}/{s['n']}  {100 * s[key] / s['n']:.0f}%".ljust(26)
    print(f"{label:<34}{cells}")


print(f"{'runs':<34}" + "".join(f"{stats[n]['runs']:<26}" for n in names))
row("fully correct, strict", "strict_full")
row("fully correct, I/l counted equal", "lenient_full")
row("invoice number, strict", "strict_num")
row("invoice number, I/l counted equal", "lenient_num")
row("invoice date", "date")