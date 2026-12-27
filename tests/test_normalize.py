from fincite.normalize import (
    normalize_clause_id,
    normalize_doc_number,
    normalize_text,
    normalize_title,
)


def test_doc_number_bracket_and_optional_words():
    assert normalize_doc_number("〔2003〕第5号") == normalize_doc_number("(2003)5号")
    assert normalize_doc_number("〔2003〕5号") == normalize_doc_number("〔2003〕第 5 号")
    assert normalize_doc_number("中国人民银行令〔2003〕第 5 号") == normalize_doc_number(
        "中国人民银行令(2003)5号"
    )


def test_doc_number_fullwidth_digits_and_spaces():
    assert normalize_doc_number("银发〔２０１９〕１ 号") == normalize_doc_number("银发〔2019〕1号")


def test_doc_number_plain_year_forms():
    # 国务院令第768号 / 令2018年第6号 两种体例
    assert normalize_doc_number("国务院令第768号") == normalize_doc_number("国务院令768号")
    assert normalize_doc_number("令2018年第6号") == normalize_doc_number("令2018年6号")


def test_title_normalize_whitespace_and_fullwidth():
    assert normalize_title(" 示例 办法 Ａ") == normalize_title("示例办法A")


def test_clause_id_normalize():
    assert normalize_clause_id("第十二 条 第二款") == normalize_clause_id("第十二条第二款")


def test_text_normalize_strips_whitespace():
    assert normalize_text("第一条  原文\n内容") == normalize_text("第一条原文内容")
