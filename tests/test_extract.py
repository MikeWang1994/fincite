from fincite.extract import count_bare_clauses, extract_citations


def test_book_title_with_clause():
    refs = extract_citations("根据《示例支付结算管理办法》第十二条第二款办理。")
    assert len(refs) == 1
    ref = refs[0]
    assert ref.title == "示例支付结算管理办法"
    assert ref.clause_id == "第十二条第二款"
    assert ref.doc_number is None


def test_book_title_with_doc_number():
    refs = extract_citations("见《示例支付结算管理办法》（TEST〔2024〕第 1 号）第一条。")
    assert len(refs) == 1
    assert refs[0].title == "示例支付结算管理办法"
    assert refs[0].clause_id == "第一条"
    assert "TEST" in refs[0].doc_number


def test_bare_doc_number():
    refs = extract_citations("依据银发〔2019〕1 号相关规定执行。")
    assert len(refs) == 1
    assert refs[0].doc_number is not None
    assert "银发" in refs[0].doc_number


def test_bare_clause_not_extracted():
    text = "根据相关规定第三条的要求办理。"
    refs = extract_citations(text)
    assert refs == []
    assert count_bare_clauses(text, refs) == 1


def test_extract_ordered_by_position():
    text = "《示例支付结算管理办法》第一条，以及银发〔2019〕1 号。"
    refs = extract_citations(text)
    assert [r.span[0] for r in refs] == sorted(r.span[0] for r in refs)
