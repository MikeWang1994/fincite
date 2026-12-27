import tempfile

from fincite.check import check_text, verify_citation
from fincite.loader import load_registry


def test_empty_registry():
    with tempfile.TemporaryDirectory() as empty:
        registry = load_registry(empty)
        assert registry.loaded_count == 0

        result = check_text("《某办法》第一条", as_of="2026-12-27", data_dir=empty)
        assert result["summary"]["UNKNOWN"] == 1
        assert result["items"][0]["reasons"] == ["no_data_loaded"]

        item = verify_citation(title="某办法", as_of="2026-12-27", data_dir=empty)
        assert item["status"] == "UNKNOWN"
        assert item["reasons"] == ["no_data_loaded"]
