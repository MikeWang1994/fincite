"""规范化工具：全半角、空白、括号、「第/号」差异不敏感。

所有规范化只做字面规整，不做语义等价、繁简折算或同义改写。
"""
from __future__ import annotations

import re
import unicodedata

_BRACKET_CHARS = "〔〕【】（）()[]{}〈〉《》"


def _to_halfwidth(s: str) -> str:
    out: list = []
    for ch in s:
        code = ord(ch)
        if code == 0x3000:  # 全角空格
            out.append(" ")
        elif 0xFF01 <= code <= 0xFF5E:  # 全角 ASCII
            out.append(chr(code - 0xFEE0))
        else:
            out.append(ch)
    return "".join(out)


def normalize_text(s: str) -> str:
    """引文/条文逐字比对用：全角转半角、NFKC、折叠并去除全部空白。"""
    if s is None:
        return ""
    s = _to_halfwidth(s)
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"\s+", "", s)
    return s


def normalize_doc_number(raw: str) -> str:
    """文号规范化：括号体例、空格、「第」「号」差异不敏感。

    例：``〔2003〕第5号`` == ``(2003)5号`` == ``〔2003〕5号``。
    """
    if not raw:
        return ""
    s = _to_halfwidth(raw)
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[〔〕【】（）()\[\]{}〈〉]", "", s)
    s = s.replace("第", "").replace("号", "")
    return s.upper()


def normalize_title(raw: str) -> str:
    """标题/别名规范化：全半角与空白不敏感。"""
    if not raw:
        return ""
    s = _to_halfwidth(raw)
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"\s+", "", s)
    return s


def normalize_clause_id(raw: str) -> str:
    """条款号规范化：全半角与空白不敏感，不做中文数字转换。"""
    if not raw:
        return ""
    s = _to_halfwidth(raw)
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"\s+", "", s)
    return s
