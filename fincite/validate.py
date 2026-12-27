"""schema 与一致性校验；--deep 时深检条文是否为留痕材料的子串。"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional

from .clock import parse_date
from .loader import resolve_data_dir
from .normalize import normalize_text
from .schema import LEVELS, STATUSES, Regulation
from .loader import load_registry

_REG_ID_RE = re.compile(r"^[a-z0-9-]+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _issue(reg_id: str, level: str, message: str) -> Dict:
    return {"reg_id": reg_id, "level": level, "message": message}


def _validate_regulation(reg: Regulation, deep: bool, root: Path) -> List[Dict]:
    issues: List[Dict] = []
    rid = reg.reg_id or "<missing>"

    if not _REG_ID_RE.match(rid):
        issues.append(_issue(rid, "error", "reg_id 不符合 [a-z0-9-]+ 体例"))

    if reg.status not in STATUSES:
        issues.append(_issue(rid, "error", "status 非法: %r" % reg.status))

    if reg.level and reg.level not in LEVELS:
        issues.append(_issue(rid, "error", "level 非法: %r" % reg.level))

    for field_name, value in (
        ("effective_from", reg.effective_from),
        ("effective_to", reg.effective_to),
        ("retrieved_at", reg.retrieved_at),
    ):
        if value and not _DATE_RE.match(value):
            issues.append(_issue(rid, "error", "%s 日期格式非法: %r" % (field_name, value)))

    if reg.status == "verified":
        missing = [
            name for name, value in (
                ("doc_number", reg.doc_number),
                ("title", reg.title),
                ("issuer", reg.issuer),
                ("level", reg.level),
                ("effective_from", reg.effective_from),
                ("source_url", reg.source_url),
                ("retrieved_at", reg.retrieved_at),
            ) if not value
        ]
        if missing:
            issues.append(_issue(rid, "error", "verified 条目缺必填字段: %s" % ", ".join(missing)))
        if not reg.clauses:
            issues.append(_issue(rid, "error", "verified 条目至少需要 1 条 clauses"))
    elif reg.status == "pending":
        if reg.doc_number or reg.effective_from or reg.source_url or reg.retrieved_at or reg.clauses:
            issues.append(_issue(rid, "error", "pending 条目不得填写文号/生效日/来源/条款"))
        issues.append(_issue(rid, "warning", "条目待核（pending），未达发布标准"))

    for clause in reg.clauses:
        if not clause.clause_id:
            issues.append(_issue(rid, "error", "存在缺 clause_id 的条款"))
        if not clause.text:
            issues.append(_issue(rid, "error", "条款 %s 缺 text" % clause.clause_id))
        for field_name, value in (
            ("effective_from", clause.effective_from),
            ("effective_to", clause.effective_to),
            ("retrieved_at", clause.retrieved_at),
        ):
            if value and not _DATE_RE.match(value):
                issues.append(_issue(rid, "error", "条款 %s %s 日期格式非法" % (clause.clause_id, field_name)))

    if deep:
        # 深检的目标是「条文正文能在原始抓取文本里逐字找到」。优先比对 raw 原文（最硬的证据），
        # 没有 raw 才退回 evidence.md。路径兼容三种写法：仓库根相对、data/ 相对、仅文件名。
        raw_path = root / "evidence" / "raw" / ("%s.txt" % reg.reg_id)
        evidence = reg.evidence_file
        candidates = []
        if evidence:
            candidates = [root.parent / evidence, root / evidence,
                          root / "evidence" / Path(evidence).name]
        ev_path = next((p for p in candidates if p.is_file()), None)
        target = raw_path if raw_path.is_file() else ev_path
        if target is None:
            issues.append(_issue(rid, "error", "--deep: 留痕文件不存在: %s" % (evidence or "(未填写)")))
        else:
            content = normalize_text(target.read_text(encoding="utf-8", errors="replace"))
            for clause in reg.clauses:
                if clause.text and normalize_text(clause.text) not in content:
                    issues.append(
                        _issue(rid, "error", "条款 %s 原文未在留痕材料中逐字命中（%s）"
                               % (clause.clause_id, target.name))
                    )

    return issues


def validate(data_dir: Optional[str] = None, deep: bool = False) -> Dict:
    root = resolve_data_dir(data_dir)
    registry = load_registry(data_dir)
    issues: List[Dict] = []
    for reg in registry.regulations:
        issues.extend(_validate_regulation(reg, deep, root))

    errors = [i for i in issues if i["level"] == "error"]
    warnings = [i for i in issues if i["level"] == "warning"]
    return {
        "regulations": registry.loaded_count,
        "issues": issues,
        "error_count": len(errors),
        "warning_count": len(warnings),
    }
