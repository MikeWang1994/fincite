import tempfile
from pathlib import Path

from fincite.check import verify_citation

FIXTURES = str(Path(__file__).parent / "fixtures")
AS_OF = "2026-12-27"


def test_pending_is_unknown_not_not_found():
    item = verify_citation(title="待核示例规定", as_of=AS_OF, data_dir=FIXTURES)
    assert item["status"] == "UNKNOWN"
    assert item["reasons"] == ["data_pending"]
    assert item["checks"]["exists"] is True


def test_title_not_in_registry():
    item = verify_citation(title="并不存在的法规名称", as_of=AS_OF, data_dir=FIXTURES)
    assert item["status"] == "NOT_FOUND"
    assert item["reasons"] == ["title_not_in_registry"]
    assert item["checks"]["exists"] is False


def test_clause_not_found():
    item = verify_citation(
        title="示例支付结算管理办法", clause="第九十九条",
        as_of=AS_OF, data_dir=FIXTURES,
    )
    assert item["status"] == "NOT_FOUND"
    assert item["reasons"] == ["clause_not_found"]


def test_not_yet_in_force():
    item = verify_citation(title="尚未生效示例办法", as_of=AS_OF, data_dir=FIXTURES)
    assert item["status"] == "STALE"
    assert item["reasons"] == ["not_yet_in_force"]


def test_superseded_or_expired_with_replacement():
    item = verify_citation(title="旧版示例资金管理规定", as_of=AS_OF, data_dir=FIXTURES)
    assert item["status"] == "STALE"
    assert item["reasons"] == ["superseded_or_expired"]
    assert item["replacement"] is not None
    assert item["replacement"]["reg_id"] == "test-replacement-0004"


def test_verbatim_mismatch_keeps_four_color():
    item = verify_citation(
        title="示例支付结算管理办法", clause="第一条",
        quote="完全不同的引文内容。", as_of=AS_OF, data_dir=FIXTURES,
    )
    assert item["status"] == "VERIFIED"
    assert item["ok"] is False
    assert item["checks"]["verbatim"] is False
    assert "verbatim_mismatch" in item["reasons"]


def test_verbatim_ellipsis_is_null():
    item = verify_citation(
        title="示例支付结算管理办法", clause="第一条",
        quote="本办法适用于示例……", as_of=AS_OF, data_dir=FIXTURES,
    )
    assert item["checks"]["verbatim"] is None


def test_exact_verbatim_match():
    item = verify_citation(
        title="示例支付结算管理办法", clause="第一条",
        quote="本办法适用于示例场景下的支付结算活动。",
        as_of=AS_OF, data_dir=FIXTURES,
    )
    assert item["status"] == "VERIFIED"
    assert item["ok"] is True
    assert item["checks"]["verbatim"] is True


def test_empty_data_dir_degrades_to_unknown():
    with tempfile.TemporaryDirectory() as empty:
        item = verify_citation(
            title="示例支付结算管理办法", as_of=AS_OF, data_dir=empty,
        )
    assert item["status"] == "UNKNOWN"
    assert item["reasons"] == ["no_data_loaded"]
