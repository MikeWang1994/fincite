"""从自由文本中抽取引用串。

可识别形态（契约 6.4）：
1. ``《法规名》第十二条`` / ``《法规名》第十二条第二款``
2. ``《法规名》（文号）第十二条``
3. 文号单独出现：``银发〔2019〕1 号``、``国务院令第 768 号`` 等
4. 无书名的裸条款引用（``根据……第 X 条``）不抽，仅计数供脚注提示。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

_CLAUSE_CORE = r"第[一二三四五六七八九十百零〇0-9]+条(?:第[一二三四五六七八九十百零〇0-9]+[款项])?"

_BOOK_RE = re.compile(
    r"《(?P<title>[^》]+)》"
    r"(?:[（(](?P<doc>[^）)]*)[）)])?"
    r"\s*(?P<clause>" + _CLAUSE_CORE + r")?"
)

_DOC_RE = re.compile(
    r"(?P<prefix>[一-龥A-Za-z]{0,20}?)"
    r"(?:[〔（(\[](?P<year>[0-9]{4})[〕）)\]])?"
    r"(?:(?P<year2>[0-9]{4})年)?"
    r"第?(?P<num>[0-9]+)\s*号"
    r"(?P<clause>" + _CLAUSE_CORE + r")?"
)

_CLAUSE_RE = re.compile(_CLAUSE_CORE)

# 文号前缀里常见的噪声词：真实文本里常写「文号中国人民银行令〔2003〕第5号」，
# 直接取前缀会把「文号」一起带进来，规范化后永远匹配不上注册表。
_NOISE_PREFIXES = (
    # 引导词/连接词：答案里常见「另据银发〔2019〕1号」「与中债字〔2025〕63号」这种写法
    "另据", "依据", "根据", "按照", "参见", "详见", "出自", "来源", "以及",
    "据", "见", "依", "按", "与", "和", "及", "、", "，", ",", "；", ";", "：", ":",
    # 文号标签
    "发文字号", "文件编号", "文号是", "文号为", "文号", "字号", "编号", "号",
)

# 合法文号前缀的结尾字：发文字号的机构部分一定以这些字收尾。
# 不以这些字收尾的「前缀」多半是正文文字（如「依据」「按照」），一律丢弃。
_ISSUER_SUFFIXES = ("令", "公告", "通知", "批复", "函", "发", "字", "规", "办", "决定")


def _clean_doc_prefix(prefix: str) -> str:
    """去掉文号前缀里的噪声词；剩余部分不像发文字号机构时整体丢弃。"""
    p = (prefix or "").strip()
    changed = True
    while changed and p:
        changed = False
        for noise in _NOISE_PREFIXES:
            if p.startswith(noise):
                p = p[len(noise):]
                changed = True
                break
    if p and not p.endswith(_ISSUER_SUFFIXES):
        return ""
    return p



@dataclass
class CitationRef:
    span: Tuple[int, int]
    raw: str
    title: Optional[str] = None
    doc_number: Optional[str] = None
    clause_id: Optional[str] = None


def _overlap(a: Tuple[int, int], b: Tuple[int, int]) -> bool:
    return not (a[1] <= b[0] or b[1] <= a[0])


def extract_citations(text: str) -> List[CitationRef]:
    """返回全部可判定引用；按出现位置排序。"""
    citations: List[CitationRef] = []
    covered: List[Tuple[int, int]] = []

    for m in _BOOK_RE.finditer(text):
        citations.append(
            CitationRef(
                span=(m.start(), m.end()),
                raw=m.group(0),
                title=m.group("title"),
                doc_number=m.group("doc"),
                clause_id=m.group("clause"),
            )
        )
        covered.append(m.span())

    for m in _DOC_RE.finditer(text):
        prefix = _clean_doc_prefix(m.group("prefix") or "")
        year = m.group("year")
        year2 = m.group("year2")
        # 既无前缀也无年份括号时，避免把孤立数字「号」误抽为文号
        if not prefix and not year and not year2:
            continue
        if any(_overlap(m.span(), s) for s in covered):
            continue
        # 用清理后的前缀重建文号串，保证「文号XXX令〔2003〕第5号」抽出的是「XXX令〔2003〕第5号」
        raw_prefix = m.group("prefix") or ""
        rest = m.group(0)[len(raw_prefix):]
        if m.group("clause") and rest.endswith(m.group("clause")):
            rest = rest[: -len(m.group("clause"))]
        doc_text = (prefix + rest).strip()
        # span 也对齐到清理后的起点，否则表格里会显示「文号中国人民银行令…」「另据银发…」这类噪声前缀
        trimmed = len(raw_prefix) - len(prefix)
        span = (m.start() + trimmed, m.end())
        citations.append(
            CitationRef(
                span=span,
                raw=text[span[0]:span[1]],
                title=None,
                doc_number=doc_text,
                clause_id=m.group("clause"),
            )
        )
        covered.append(span)


    citations.sort(key=lambda c: c.span[0])
    return citations


def count_bare_clauses(text: str, citations: List[CitationRef]) -> int:
    """未被任何引用覆盖的裸条款出现次数（``第 X 条`` 形态）。"""
    covered = [c.span for c in citations]
    n = 0
    for m in _CLAUSE_RE.finditer(text):
        if any(_overlap(m.span(), s) for s in covered):
            continue
        n += 1
    return n
