"""Extract structured invoice data from a PDF with Gemini."""
import argparse
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from extractor.schema import Invoice

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DEFAULT_MODEL = os.getenv("DOC_MODEL", "gemini-3.5-flash-lite")
MAX_ATTEMPTS = 4
RETRYABLE = ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED")

PROMPT = """Extract the invoice data from this document.
Rules:
- invoice_date must be in YYYY-MM-DD format, whatever format the document uses.
- For numeric dates where the day and month are both 12 or less (for example
  03/04/2025), read the date month-first when the currency is USD and day-first
  for any other currency.
- Amounts are plain numbers with a dot as the decimal separator, with no currency
  symbols and no thousands separators (for example 1.234,50 EUR becomes 1234.5).
- currency is the 3-letter code (USD, EUR or GBP).
- Copy the vendor name and the invoice number exactly as printed.
- Include every line item."""

_client = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    return _client


def extract_invoice(pdf_path, model: str | None = None) -> dict:
    """Return {'invoice': dict or None, 'error': str or None, 'model', 'latency_s', 'tokens'}."""
    model = model or DEFAULT_MODEL
    pdf_bytes = Path(pdf_path).read_bytes()
    contents = [types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"), PROMPT]
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=Invoice,
        temperature=0,
        max_output_tokens=8192,
    )

    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.time()
        try:
            response = _get_client().models.generate_content(
                model=model, contents=contents, config=config)
            invoice = response.parsed
            if isinstance(invoice, dict):
                invoice = Invoice(**invoice)
            if invoice is None and response.text:
                invoice = Invoice.model_validate_json(response.text)
            if invoice is None:
                raise ValueError("model returned no parsable output")
            usage = response.usage_metadata
            return {
                "invoice": invoice.model_dump(), "error": None, "model": model,
                "latency_s": round(time.time() - start, 1),
                "tokens": getattr(usage, "total_token_count", None) if usage else None,
            }
        except Exception as exc:
            last_error = str(exc)[:300]
            if attempt < MAX_ATTEMPTS and any(code in last_error for code in RETRYABLE):
                wait = 10 * attempt
                print(f"   attempt {attempt} failed ({last_error[:80]}); waiting {wait}s")
                time.sleep(wait)
                continue
            break

    return {"invoice": None, "error": last_error, "model": model,
            "latency_s": None, "tokens": None}


def main():
    parser = argparse.ArgumentParser(description="Extract one invoice PDF with Gemini")
    parser.add_argument("pdf")
    parser.add_argument("--model", default=None)
    args = parser.parse_args()

    result = extract_invoice(args.pdf, args.model)
    if result["error"]:
        print("ERROR:", result["error"])
        return

    print(json.dumps(result["invoice"], indent=2))
    print(f"\nmodel={result['model']}  latency={result['latency_s']}s  tokens={result['tokens']}")

    truth_path = Path(args.pdf).with_suffix(".json")
    if truth_path.exists():
        truth = json.loads(truth_path.read_text(encoding="utf-8"))
        print(f"expected total {truth['total']}  |  extracted total {result['invoice']['total']}")


if __name__ == "__main__":
    main()