# -*- coding: utf-8 -*-
"""待核（pending）条目必须是一个已知的、有边界的集合。

待核是刻意的设计：官方来源里拿不到可逐字自证的现行版本全文时，宁可留空也不编。
但"刻意"必须可审计 —— 如果哪天有人抓取失败就顺手标个 pending，缺口会悄悄变大，
而 `validate --deep` 只报 warning、不报 error，CI 就再也发现不了。

这个测试把待核集合钉死。新增或移除待核条目时，必须同时改这里的 EXPECTED，
并在 `docs/blockers/` 留一条原因说明 —— 让人看见你为什么加。

直接可跑：python tests/test_pending_set.py
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import yaml  # noqa: E402

# 当前已知的两条，原因见 BLOCKERS.md「数据侧」一节：
# 允许域名内没有可逐字核对的现行版本 HTML 全文（PDF 文本层破坏全角标点）。
EXPECTED = {
    "npc-commercial-bank": "商业银行法：2015 修正版无干净 HTML，PDF 文本层把全角逗号转半角",
    "npc-cyber-security": "网络安全法：2025 修正后全文无干净 HTML，公报 PDF 同样破坏全角标点",
}

DATA = REPO / "data" / "regulations"


def load_entries():
    entries = {}
    for path in sorted(DATA.glob("*.yaml")):
        with path.open("r", encoding="utf-8") as fh:
            doc = yaml.safe_load(fh) or {}
        entries[doc.get("reg_id") or path.stem] = doc
    return entries


def check_pending_set() -> list[str]:
    problems: list[str] = []
    entries = load_entries()
    if not entries:
        return ["没有读到任何法规 YAML：{0}".format(DATA)]

    pending = {rid for rid, doc in entries.items() if doc.get("status") == "pending"}
    missing = sorted(set(EXPECTED) - pending)
    unexpected = sorted(pending - set(EXPECTED))
    if missing:
        problems.append("预期待核但已不是 pending（是否已补齐？请同步更新本文件）：" + ", ".join(missing))
    if unexpected:
        problems.append("多出未登记的待核条目（请在 blockers 说明原因后加进 EXPECTED）：" + ", ".join(unexpected))
    return problems


def test_pending_set_is_known():
    problems = check_pending_set()
    assert not problems, "\n".join(problems)


def test_pending_entries_have_empty_fields():
    """待核条目必须把无法核实的字段留空，不许填半真半假的默认值。"""
    entries = load_entries()
    for rid in EXPECTED:
        doc = entries.get(rid)
        assert doc is not None, "缺少条目：{0}".format(rid)
        for field in ("doc_number", "effective_from", "source_url", "retrieved_at"):
            assert not doc.get(field), "{0}.{1} 应为空，实际：{2!r}".format(rid, field, doc.get(field))
        assert not doc.get("clauses"), "{0}.clauses 应为空".format(rid)


if __name__ == "__main__":
    issues = check_pending_set()
    if issues:
        for line in issues:
            print("[FAIL] " + line)
        raise SystemExit(1)
    print("待核集合符合预期：{0}".format(", ".join(sorted(EXPECTED))))
