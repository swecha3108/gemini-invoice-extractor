"""Turn the clean invoice PDFs into degraded, image-only 'scanned' PDFs."""
import argparse
import io
import random
import shutil
from pathlib import Path

import pymupdf as fitz  # PyMuPDF
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "invoices"
DST = ROOT / "data" / "invoices_scanned"
DPI = 100  # low resolution on purpose


def degrade(img: Image.Image, rng: random.Random) -> Image.Image:
    img = img.convert("L")
    img = img.rotate(rng.uniform(-2.0, 2.0), resample=Image.BICUBIC, fillcolor=255)
    img = img.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.6, 1.1)))
    noise = Image.effect_noise(img.size, rng.uniform(12, 25))
    img = Image.blend(img, noise, 0.12)
    buffer = io.BytesIO()                      # JPEG round trip adds compression artifacts
    img.save(buffer, format="JPEG", quality=50)
    buffer.seek(0)
    return Image.open(buffer).convert("L")


def main(seed: int):
    DST.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    for pdf in sorted(SRC.glob("inv_*.pdf")):
        page = fitz.open(pdf)[0]
        pix = page.get_pixmap(dpi=DPI)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        degrade(img, rng).save(DST / pdf.name, "PDF", resolution=float(DPI))
        shutil.copy(pdf.with_suffix(".json"), DST / pdf.with_suffix(".json").name)
        print(f"{pdf.name} -> scanned")
    print(f"\nWrote scanned invoices to {DST.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=7)
    main(parser.parse_args().seed)