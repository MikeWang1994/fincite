# -*- coding: utf-8 -*-
"""Fetch an official page and save stripped text to data/evidence/raw/<reg_id>.txt.

Usage:
    python fetch_raw.py <reg_id> <url>
"""
import html
import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "evidence" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def strip_html(raw: str) -> str:
    # remove scripts/styles
    raw = re.sub(r"<script[\s\S]*?</script>", "", raw, flags=re.I)
    raw = re.sub(r"<style[\s\S]*?</style>", "", raw, flags=re.I)
    raw = re.sub(r"<head[\s\S]*?</head>", "", raw, flags=re.I)
    # turn block tags into newlines
    raw = re.sub(r"<(br|/p|/div|/li|/h[1-6]|/tr|/section|/article)[^>]*>", "\n", raw, flags=re.I)
    raw = re.sub(r"<[^>]+>", "", raw)
    raw = html.unescape(raw)
    lines = [ln.strip() for ln in raw.splitlines()]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)


def main() -> None:
    reg_id, url = sys.argv[1], sys.argv[2]
    resp = requests.get(url, headers=HEADERS, timeout=30)
    if resp.encoding is None or resp.encoding.lower() in ("iso-8859-1",):
        resp.encoding = resp.apparent_encoding
    resp.raise_for_status()
    text = strip_html(resp.text)
    out = RAW_DIR / f"{reg_id}.txt"
    out.write_text(text, encoding="utf-8")
    print(f"reg_id={reg_id}")
    print(f"status={resp.status_code} encoding={resp.encoding} chars={len(text)}")
    print(f"saved={out}")
    print("---- head ----")
    print("\n".join(text.splitlines()[:15]))


if __name__ == "__main__":
    main()
