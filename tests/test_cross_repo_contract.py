"""跨仓库契约：harness 题库里的每个 citation ref 都必须能在本库解析。

题库文件不存在时跳过（CI 两仓库齐全后该用例自动生效）。
"""
from pathlib import Path

import pytest
import yaml

from fincite.loader import load_registry

QUESTIONS = (
    Path(__file__).resolve().parent.parent.parent
    / "harness" / "datasets" / "questions.yaml"
)


def test_cross_repo_contract():
    if not QUESTIONS.is_file():
        pytest.skip("harness 题库不存在: %s" % QUESTIONS)

    registry = load_registry(None)
    data = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8")) or []
    if isinstance(data, dict):
        questions = data.get("questions") or []
    else:
        questions = data

    failures = []
    for question in questions:
        for anchor in question.get("anchors") or []:
            ref = anchor.get("ref") or ""
            if not ref:
                continue
            reg_id, _, clause_id = ref.partition("#")
            reg = registry.by_reg_id.get(reg_id)
            if reg is None:
                failures.append("ref %s: 法规未入库" % ref)
                continue
            if clause_id and reg.clause_by_id(clause_id) is None:
                failures.append("ref %s: 条款未入库" % ref)

    assert not failures, "; ".join(failures)
