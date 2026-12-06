"""Print the summary of a saved eval run.
Usage: python evals\\report.py [path-to-results-file]
Without an argument it shows the newest run on the scanned invoices."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RESULTS = Path(__file__).resolve().parent / "results"

if len(sys.argv) > 1:
    path = Path(sys.argv[1])
else:
    files = sorted(RESULTS.glob("run_invoices_scanned_*.json"),
                   key=lambda p: p.stat().st_mtime)
    path = files[-1]

data = json.loads(path.read_text(encoding="utf-8"))
records = data["records"]
print("File:", path.name)
print("Model:", data["model"], "  dataset:", data.get("dataset"))

fully = sum(1 for r in records if r["fully_correct"])
print(f"Invoices fully correct: {fully}/{len(records)}")

print("\nField accuracy:")
for field, (correct, total) in data["field_stats"].items():
    if total:
        print(f"  {field:<18}{correct}/{total}")

latencies = [r["latency_s"] for r in records if r.get("latency_s")]
tokens = [r["tokens"] for r in records if r.get("tokens")]
if latencies:
    print(f"\nAverage latency: {sum(latencies) / len(latencies):.1f}s")
if tokens:
    print(f"Average tokens per invoice: {sum(tokens) / len(tokens):.0f}")
print("Errors (not scored):", len(data["errors"]))

problems = [(r["id"], r["currency"], p) for r in records for p in r["problems"]]
if problems:
    print("\nMismatches:")
    for invoice_id, currency, problem in problems:
        print(f"  {invoice_id} ({currency}): {problem}")
else:
    print("\nNo mismatches.")