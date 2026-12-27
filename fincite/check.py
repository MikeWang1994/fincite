"""四色判定引擎：存在性 + 时效性 + 逐字一致性，严格按契约第 4 节优先级。"""
from __future__ import annotations

import hashlib
from datetime import date
from typing import Dict, List, Optional

from .clock import Clock, parse_date
from .extract import CitationRef, extract_citations, count_bare_clauses
from .loader import Registry, load_registry
from .normalize import normalize_text
from .schema import Regulation

STATUSES = ["VERIFIED", "STALE", "NOT_FOUND", "UNKNOWN"]

_ELLIPSIS = ("…", "...")


def _has_ellipsis(quote: str) -> bool:
    return any(e in quote for e in _ELLIPSIS)


def _verbatim_match(reg: Regulation, clause_id: Optional[str], quote: str) -> bool:
    target = normalize_text(quote)
    if clause_id:
        clause = reg.clause_by_id(clause_id)
        if clause is None:
            return False
        return normalize_text(clause.text) == target
    for clause in reg.clauses:
        if normalize_text(clause.text) == target:
            return True
    return False


def _replacement(registry: Registry, reg: Regulation) -> Optional[Dict]:
    if not reg.doc_number:
        return None
    for other in registry.regulations:
        if other.reg_id == reg.reg_id:
            continue
        if reg.doc_number in other.supersedes:
            return {
                "reg_id": other.reg_id,
                "title": other.title,
                "doc_number": other.doc_number,
            }
    return None


def _sources(reg: Regulation) -> List[Dict]:
    if not reg.source_url:
        return []
    return [
        {
            "label": "官方原文",
            "url": reg.source_url,
            "retrieved_at": reg.retrieved_at,
        }
    ]


def judge(
    registry: Registry,
    clock: Clock,
    doc_number: Optional[str] = None,
    title: Optional[str] = None,
    clause_id: Optional[str] = None,
    quote: Optional[str] = None,
    span: Optional[List[int]] = None,
    raw: Optional[str] = None,
) -> Dict:
    reasons: List[str] = []
    checks: Dict[str, Optional[bool]] = {"exists": None, "in_force": None, "verbatim": None}
    status = "UNKNOWN"
    matched_by: Optional[str] = None
    reg: Optional[Regulation] = None
    replacement: Optional[Dict] = None
    canonical_doc = ""
    canonical_title = ""

    # 优先级 0：数据目录为空，不得判 NOT_FOUND，降级 UNKNOWN/no_data_loaded。
    if registry.loaded_count == 0:
        reasons.append("no_data_loaded")
        return _item(
            span=span, quote=raw or "", doc_number=doc_number, reg_id=None,
            clause_id=clause_id, status=status, reasons=reasons, checks=checks,
            sources=[], replacement=None, matched_by=None,
            canonical_doc_number="", canonical_title="",
        )

    # 优先级 1：文号与法规名都解析不出。
    if not doc_number and not title:
        reasons.append("parse_failed")
        return _item(
            span=span, quote=raw or "", doc_number=doc_number, reg_id=None,
            clause_id=clause_id, status=status, reasons=reasons, checks=checks,
            sources=[], replacement=None, matched_by=None,
            canonical_doc_number="", canonical_title="",
        )

    reg, matched_by = registry.resolve(doc_number, title)

    # 优先级 3：库内无命中。
    if reg is None:
        checks["exists"] = False
        reasons.append("doc_number_not_in_registry" if doc_number else "title_not_in_registry")
        return _item(
            span=span, quote=raw or "", doc_number=doc_number, reg_id=None,
            clause_id=clause_id, status="NOT_FOUND", reasons=reasons, checks=checks,
            sources=[], replacement=None, matched_by=None,
            canonical_doc_number="", canonical_title="",
        )

    checks["exists"] = True
    canonical_doc = reg.doc_number
    canonical_title = reg.title

    # 优先级 2：条目待核（pending），不给肯定结论。
    if reg.status == "pending":
        reasons.append("data_pending")
        return _item(
            span=span, quote=raw or "", doc_number=reg.doc_number, reg_id=reg.reg_id,
            clause_id=clause_id, status=status, reasons=reasons, checks=checks,
            sources=_sources(reg), replacement=None, matched_by=matched_by,
            canonical_doc_number=canonical_doc, canonical_title=canonical_title,
        )

    # 优先级 4：条款号给定但条款不在库内（法规已 verified）。
    if clause_id and reg.clause_by_id(clause_id) is None:
        reasons.append("clause_not_found")
        return _item(
            span=span, quote=raw or "", doc_number=reg.doc_number, reg_id=reg.reg_id,
            clause_id=clause_id, status="NOT_FOUND", reasons=reasons, checks=checks,
            sources=_sources(reg), replacement=None, matched_by=matched_by,
            canonical_doc_number=canonical_doc, canonical_title=canonical_title,
        )

    in_force = clock.in_force(reg.effective_from, reg.effective_to)
    checks["in_force"] = in_force

    # 优先级 5：早于生效日。
    if in_force is False and reg.effective_from and clock.as_of < parse_date(reg.effective_from):
        reasons.append("not_yet_in_force")
        return _item(
            span=span, quote=raw or "", doc_number=reg.doc_number, reg_id=reg.reg_id,
            clause_id=clause_id, status="STALE", reasons=reasons, checks=checks,
            sources=_sources(reg), replacement=None, matched_by=matched_by,
            canonical_doc_number=canonical_doc, canonical_title=canonical_title,
        )

    # 优先级 6：晚于失效日。
    if in_force is False:
        reasons.append("superseded_or_expired")
        replacement = _replacement(registry, reg)
        return _item(
            span=span, quote=raw or "", doc_number=reg.doc_number, reg_id=reg.reg_id,
            clause_id=clause_id, status="STALE", reasons=reasons, checks=checks,
            sources=_sources(reg), replacement=replacement, matched_by=matched_by,
            canonical_doc_number=canonical_doc, canonical_title=canonical_title,
        )

    # 优先级 7：VERIFIED。逐字不一致不改变四色，只令 ok=false。
    status = "VERIFIED"
    if quote is not None and quote != "":
        if _has_ellipsis(quote):
            checks["verbatim"] = None
        else:
            checks["verbatim"] = _verbatim_match(reg, clause_id, quote)
            if checks["verbatim"] is False:
                reasons.append("verbatim_mismatch")

    return _item(
        span=span, quote=raw or "", doc_number=reg.doc_number, reg_id=reg.reg_id,
        clause_id=clause_id, status=status, reasons=reasons, checks=checks,
        sources=_sources(reg), replacement=None, matched_by=matched_by,
        canonical_doc_number=canonical_doc, canonical_title=canonical_title,
    )


def _item(
    span: Optional[List[int]],
    quote: str,
    doc_number: Optional[str],
    reg_id: Optional[str],
    clause_id: Optional[str],
    status: str,
    reasons: List[str],
    checks: Dict[str, Optional[bool]],
    sources: List[Dict],
    replacement: Optional[Dict],
    matched_by: Optional[str],
    canonical_doc_number: str,
    canonical_title: str,
) -> Dict:
    ok = status == "VERIFIED" and all(v is None or v is True for v in checks.values())
    return {
        "index": 0,
        "span": list(span) if span else None,
        "quote": quote,
        "doc_number": doc_number,
        "reg_id": reg_id,
        "clause_id": clause_id,
        "status": status,
        "ok": ok,
        "reasons": reasons,
        "checks": checks,
        "sources": sources,
        "replacement": replacement,
        "detail": {
            "matched_by": matched_by,
            "canonical_doc_number": canonical_doc_number,
            "canonical_title": canonical_title,
        },
    }


def check_text(
    text: str,
    as_of: Optional[str] = None,
    data_dir: Optional[str] = None,
) -> Dict:
    """对一段自由文本做全量引用判定，返回 6.1 约定的结果结构。"""
    registry = load_registry(data_dir)
    clock = Clock(as_of) if as_of else Clock(date.today())
    refs = extract_citations(text)

    items: List[Dict] = []
    for i, ref in enumerate(refs, start=1):
        item = judge(
            registry, clock,
            doc_number=ref.doc_number, title=ref.title, clause_id=ref.clause_id,
            quote=None, span=list(ref.span), raw=ref.raw,
        )
        item["index"] = i
        items.append(item)

    summary = _summary(items)
    summary["bare_clauses"] = count_bare_clauses(text, refs)

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {
        "engine_version": "0.1.0",
        "as_of": clock.as_of.isoformat(),
        "input": {"source": "<text>", "chars": len(text), "sha256": digest},
        "summary": summary,
        "items": items,
    }


def verify_citation(
    doc_number: Optional[str] = None,
    title: Optional[str] = None,
    clause: Optional[str] = None,
    quote: Optional[str] = None,
    as_of: Optional[str] = None,
    data_dir: Optional[str] = None,
) -> Dict:
    """单条引用判定，供评测判分器调用。"""
    registry = load_registry(data_dir)
    clock = Clock(as_of) if as_of else Clock(date.today())
    item = judge(
        registry, clock,
        doc_number=doc_number, title=title, clause_id=clause, quote=quote,
    )
    item["engine_version"] = "0.1.0"
    item["as_of"] = clock.as_of.isoformat()
    return item


def _summary(items: List[Dict]) -> Dict:
    counts = {s: 0 for s in STATUSES}
    mismatch = 0
    ok_all = True
    for it in items:
        counts[it["status"]] += 1
        if "verbatim_mismatch" in it["reasons"]:
            mismatch += 1
        if not it["ok"]:
            ok_all = False
    return {
        "total": len(items),
        "VERIFIED": counts["VERIFIED"],
        "STALE": counts["STALE"],
        "NOT_FOUND": counts["NOT_FOUND"],
        "UNKNOWN": counts["UNKNOWN"],
        "verbatim_mismatch": mismatch,
        "ok": ok_all,
    }
