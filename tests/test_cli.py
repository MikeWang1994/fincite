import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = str(REPO_ROOT / "tests" / "fixtures")
ENV = dict(os.environ)
ENV["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + ENV.get("PYTHONPATH", "")


def _run(*argv):
    return subprocess.run(
        [sys.executable, "-m", "fincite"] + list(argv),
        cwd=str(REPO_ROOT), env=ENV, capture_output=True, text=True, encoding="utf-8",
    )


def test_check_json():
    text = "依据《示例支付结算管理办法》第一条办理。"
    txt = REPO_ROOT / "tests" / "tmp_check.txt"
    txt.write_text(text, encoding="utf-8")
    try:
        proc = _run("check", str(txt), "--as-of", "2026-12-27",
                    "--format", "json", "--data-dir", FIXTURES)
    finally:
        txt.unlink(missing_ok=True)
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["engine_version"] == "0.1.0"
    assert payload["summary"]["total"] == 1
    item = payload["items"][0]
    assert item["status"] == "VERIFIED"
    assert item["reg_id"] == "test-verified-0001"


def test_verify_exit_zero_and_three():
    ok = _run("verify", "--title", "示例支付结算管理办法", "--clause", "第一条",
              "--as-of", "2026-12-27", "--data-dir", FIXTURES, "--json")
    assert ok.returncode == 0, ok.stderr
    miss = _run("verify", "--title", "完全不存在的名称", "--as-of", "2026-12-27",
                "--data-dir", FIXTURES, "--json")
    assert miss.returncode == 3


def test_validate_fixtures():
    proc = _run("validate", "--data-dir", FIXTURES)
    assert proc.returncode == 0, proc.stderr


def test_list_json():
    proc = _run("list", "--format", "json", "--data-dir", FIXTURES)
    assert proc.returncode == 0, proc.stderr
    rows = json.loads(proc.stdout)
    assert any(r["reg_id"] == "test-verified-0001" for r in rows)
