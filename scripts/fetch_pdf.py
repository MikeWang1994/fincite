# -*- coding: utf-8 -*-
"""Fetch an official PDF and save extracted text to data/evidence/raw/<reg_id>.txt.

Usage:
    python fetch_pdf.py <reg_id> <url> [start_marker] [end_marker]
"""
import re
import sys
from pathlib import Path

import requests
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "evidence" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}


def main() -> None:
    reg_id, url = sys.argv[1], sys.argv[2]
    start_marker = sys.argv[3] if len(sys.argv) > 3 else None
    end_marker = sys.argv[4] if len(sys.argv) > 4 else None
    resp = requests.get(url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    pdf_path = RAW_DIR / f"{reg_id}.pdf"
    pdf_path.write_bytes(resp.content)

    reader = PdfReader(str(pdf_path))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    text = "\n".join(parts)
    if start_marker and end_marker:
        i = text.find(start_marker)
        j = text.find(end_marker, i + 1) if i >= 0 else -1
        if i >= 0 and j >= 0:
            text = text[i:j]
    out = RAW_DIR / f"{reg_id}.txt"
    out.write_text(text, encoding="utf-8")
    print(f"reg_id={reg_id} pages={len(reader.pages)} chars={len(text)}")
    print(f"saved={out}")
    print("---- head ----")
    print("\n".join(text.splitlines()[:12]))


if __name__ == "__main__":
    main()
