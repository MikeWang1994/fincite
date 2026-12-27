# -*- coding: utf-8 -*-
"""回归：文号前后常带引导词与标签，抽取结果必须落到真正的发文字号上。

真实答案里的引文几乎不会干净地只写「银发〔2019〕1号」，常见写法是
「文号中国人民银行令〔2003〕第5号」「另据银发〔2019〕1号」「与中债字〔2025〕63号」。
抽错的结果不是显示难看，而是把正确引用判成 NOT_FOUND——这比漏抽更伤。
"""

from fincite.extract import extract_citations
from fincite.normalize import normalize_doc_number


def _docs(text):
    return [c.doc_number for c in extract_citations(text)]


def test_label_prefix_is_stripped():
    got = _docs("文号中国人民银行令〔2003〕第5号")
    assert got == ["中国人民银行令〔2003〕第5号"]


def test_leading_verb_is_stripped():
    got = _docs("另据银发〔2019〕1号")
    assert got == ["银发〔2019〕1号"]


def test_conjunction_is_stripped():
    got = _docs("与中债字〔2025〕63号")
    assert got == ["中债字〔2025〕63号"]


def test_verb_and_label_in_one_string():
    text = "依据《人民币银行结算账户管理办法》第二条，文号中国人民银行令〔2003〕第5号。"
    assert "中国人民银行令〔2003〕第5号" in _docs(text)


def test_bare_year_number_without_issuer_is_not_guessed_as_full_number():
    """只有年份+序号时不得凭空补机构名：抽出的是裸文号，交由判定层给 NOT_FOUND/UNKNOWN。"""
    got = _docs("〔2020〕12号")
    assert got == ["〔2020〕12号"]


def test_normalization_makes_labels_irrelevant():
    a = normalize_doc_number("中国人民银行令〔2003〕第5号")
    b = normalize_doc_number("中国人民银行令(2003)5号")
    assert a == b


def test_span_starts_at_cleaned_prefix():
    text = "文号中国人民银行令〔2003〕第5号"
    item = extract_citations(text)[0]
    assert text[item.span[0]:item.span[1]] == "中国人民银行令〔2003〕第5号"
