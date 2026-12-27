"""数据模型与字段校验。

只做结构与字面约束，不做语义推断。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

LEVELS = ["法律", "行政法规", "部门规章", "规范性文件", "司法解释"]
STATUSES = ["verified", "pending"]

_REG_ID_RE = re.compile(r"^[a-z0-9-]+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class Clause:
    clause_id: str = ""
    text: str = ""
    effective_from: str = ""
    effective_to: str = ""
    source_url: str = ""
    retrieved_at: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Clause":
        return cls(
            clause_id=str(data.get("clause_id", "") or ""),
            text=str(data.get("text", "") or ""),
            effective_from=str(data.get("effective_from", "") or ""),
            effective_to=str(data.get("effective_to", "") or ""),
            source_url=str(data.get("source_url", "") or ""),
            retrieved_at=str(data.get("retrieved_at", "") or ""),
        )


@dataclass
class Regulation:
    reg_id: str
    doc_number: str = ""
    title: str = ""
    title_aliases: List[str] = field(default_factory=list)
    issuer: str = ""
    level: str = ""
    effective_from: str = ""
    effective_to: str = ""
    status: str = "pending"
    supersedes: List[str] = field(default_factory=list)
    source_url: str = ""
    retrieved_at: str = ""
    evidence_file: str = ""
    notes: str = ""
    clauses: List[Clause] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Regulation":
        aliases = data.get("title_aliases") or []
        supersedes = data.get("supersedes") or []
        clauses = [Clause.from_dict(c) for c in (data.get("clauses") or [])]
        return cls(
            reg_id=str(data.get("reg_id", "") or ""),
            doc_number=str(data.get("doc_number", "") or ""),
            title=str(data.get("title", "") or ""),
            title_aliases=[str(a) for a in aliases],
            issuer=str(data.get("issuer", "") or ""),
            level=str(data.get("level", "") or ""),
            effective_from=str(data.get("effective_from", "") or ""),
            effective_to=str(data.get("effective_to", "") or ""),
            status=str(data.get("status", "pending") or "pending"),
            supersedes=[str(s) for s in supersedes],
            source_url=str(data.get("source_url", "") or ""),
            retrieved_at=str(data.get("retrieved_at", "") or ""),
            evidence_file=str(data.get("evidence_file", "") or ""),
            notes=str(data.get("notes", "") or ""),
            clauses=clauses,
        )

    def clause_by_id(self, clause_id: str) -> Optional[Clause]:
        from .normalize import normalize_clause_id

        target = normalize_clause_id(clause_id)
        for c in self.clauses:
            if normalize_clause_id(c.clause_id) == target:
                return c
        return None
