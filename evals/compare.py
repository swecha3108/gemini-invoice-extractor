"""Compare models on saved eval runs.
Usage: python evals\\compare.py --dataset invoices_hard_scanned --after 20261205_162000"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RESULTS = Path(__file__).resolve().parent / "results"

parser = argparse.ArgumentParser()
parser.add_argument("--dataset", required=True)
parser.add_argument("--after", default="00000000_000000",
                    help="ignore runs older than this timestamp, e.g. 20261205_162000")
args = parser.parse_args()

models = defaultdict(lambda: {"runs": 0, "invoices": 0, "full": 0, "errors": 0,
                              "fields": defaultdict(lambda: [0, 0]),
                              "latency": [], "tokens": []})

for path in sorted(RESULTS.glob("run_*.json")):
    if path.stem[-15:] < args.after:
        continue
    data = json.loads(path.read_text(encoding="utf-8"))
    if (data.get("dataset") or "invoices") != args.dataset:
        continue
    entry = models[data["model"]]
    entry["runs"] += 1
    entry["errors"] += len(data["errors"])
    for record in data["records"]:
        entry["invoices"] += 1
        entry["full"] += 1 if record["fully_correct"] else 0
        if record.get("latency_s"):
            entry["latency"].append(record["latency_s"])
        if record.get("tokens"):
            entry["tokens"].append(record["tokens"])
    for field, (correct, total) in data["field_stats"].items():
        entry["fields"][field][0] += correct
        entry["fields"][field][1] += total

if not models:
    print("No matching runs found.")
    sys.exit()

names = sorted(models)
width = 26
print(f"Dataset: {args.dataset}   (runs after {args.after})\n")
print(f"{'':<20}" + "".join(f"{n:<{width}}" for n in names))


def line(label, getter):
    print(f"{label:<20}" + "".join(f"{getter(models[n]):<{width}}" for n in names))


def pct(correct, total):
    return f"{correct}/{total}  {100 * correct / total:.0f}%" if total else "-"


def avg(values, digits=1):
    return f"{sum(values) / len(values):.{digits}f}" if values else "-"


line("runs", lambda m: m["runs"])
line("invoices scored", lambda m: m["invoices"])
line("fully correct", lambda m: pct(m["full"], m["invoices"]))
for field in ["invoice_number", "invoice_date", "vendor_name", "currency",
              "subtotal", "tax", "total", "line_item_count",
              "item_description", "item_quantity", "item_unit_price", "item_amount"]:
    line(field, lambda m, f=field: pct(*m["fields"][f]))
line("avg latency (s)", lambda m: avg(m["latency"]))
line("avg tokens", lambda m: avg(m["tokens"], 0))
line("errors", lambda m: m["errors"])