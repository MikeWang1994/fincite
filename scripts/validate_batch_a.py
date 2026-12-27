# -*- coding: utf-8 -*-
"""Batch A self-check: schema fields, clause substring vs raw, tally, link liveness."""
import re
import sys
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
REG_DIR = ROOT / "data" / "regulations"
RAW_DIR = ROOT / "data" / "evidence" / "raw"

EXPECTED = [
    "npc-pbc-law", "npc-commercial-bank", "npc-negotiable-instruments",
    "npc-securities", "npc-aml", "npc-personal-info", "npc-data-security",
    "npc-cyber-security", "statecouncil-nonbank-payment",
    "statecouncil-network-data", "statecouncil-deposit-insurance",
]

HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/120.0.0.0"}


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def head_or_get(url: str):
    try:
        r = requests.head(url, headers=HEADERS, timeout=15, allow_redirects=True)
        if r.status_code in (405, 403, 400):
            r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        return r.status_code
    except Exception as e:
        return f"ERR:{type(e).__name__}"


def main() -> int:
    problems = []
    verified = pending = 0
    total_clauses = 0
    rows = []

    for reg_id in EXPECTED:
        y = REG_DIR / f"{reg_id}.yaml"
        if not y.exists():
            problems.append(f"[missing] {reg_id}: yaml not found")
            continue
        data = yaml.safe_load(y.read_text(encoding="utf-8"))
        raw = RAW_DIR / f"{reg_id}.txt"
        raw_text = raw.read_text(encoding="utf-8") if raw.exists() else ""
        raw_norm = norm(raw_text)

        status = data.get("status")
        clauses = data.get("clauses") or []
        total_clauses += len(clauses)

        if status == "verified":
            verified += 1
            required = ["doc_number", "title", "issuer", "level", "effective_from",
                        "source_url", "retrieved_at"]
            for f in required:
                if not data.get(f):
                    problems.append(f"[verified-empty] {reg_id}: {f}")
            if not clauses:
                problems.append(f"[verified-no-clause] {reg_id}")
            for c in clauses:
                cid = c.get("clause_id", "?")
                text = c.get("text", "")
                if norm(text) not in raw_norm:
                    problems.append(f"[substring] {reg_id}#{cid} NOT in raw")
        elif status == "pending":
            pending += 1
            for f in ["doc_number", "effective_from", "source_url", "retrieved_at"]:
                if data.get(f):
                    problems.append(f"[pending-should-be-empty] {reg_id}: {f}={data.get(f)}")
            if clauses:
                problems.append(f"[pending-has-clauses] {reg_id}")
        else:
            problems.append(f"[bad-status] {reg_id}: {status}")

        link = data.get("source_url") or ""
        code = head_or_get(link) if link else "-"
        rows.append((reg_id, status, len(clauses), data.get("doc_number", ""),
                     data.get("effective_from", ""), code, link))

    print(f"regulations: verified={verified} pending={pending} total_clauses={total_clauses}")
    print("reg_id | status | clauses | doc_number | effective_from | link")
    for r in rows:
        print(" | ".join(str(x) for x in r))

    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print(" -", p)
        return 1
    print("\nOK: all checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
