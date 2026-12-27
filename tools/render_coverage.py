"""把覆盖清单渲染成 README 里那张表。

为什么单独一个脚本：README 的覆盖表是「可信度」本身，手工维护必然过期。
数据一变就重新生成，表里每一行的状态、生效日、抓取日都来自 YAML，不来自记忆。

用法：
    python tools/render_coverage.py --data-dir data            # 打印 markdown
    python tools/render_coverage.py --data-dir data --write     # 原地替换 README 里的标记块
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

BEGIN = "<!-- coverage:begin -->"
END = "<!-- coverage:end -->"


def load(data_dir: Path):
    rows = []
    for path in sorted((data_dir / "regulations").glob("*.yaml")):
        with path.open(encoding="utf-8") as fh:
            reg = yaml.safe_load(fh) or {}
        rows.append(reg)
    rows.sort(key=lambda r: (r.get("level", ""), r.get("reg_id", "")))
    return rows


def render(rows) -> str:
    verified = [r for r in rows if r.get("status") == "verified"]
    pending = [r for r in rows if r.get("status") != "verified"]
    clauses = sum(len(r.get("clauses") or []) for r in rows)

    out = []
    out.append("共 %d 部，其中已核实 %d 部（%d 条条款），待核 %d 部。"
               % (len(rows), len(verified), clauses, len(pending)))
    out.append("")
    out.append("| 法规 | 文号 | 层级 | 生效日 | 抓取日 | 条款 | 状态 | 官方原文 |")
    out.append("|---|---|---|---|---|---|---|---|")
    for r in rows:
        title = r.get("title") or "（标题待核）"
        doc = r.get("doc_number") or "—"
        level = r.get("level") or "—"
        eff = r.get("effective_from") or "—"
        got = r.get("retrieved_at") or "—"
        n = len(r.get("clauses") or [])
        status = "verified" if r.get("status") == "verified" else "**待核**"
        url = r.get("source_url") or ""
        link = "[原文](%s)" % url if url else "—"
        out.append("| %s | %s | %s | %s | %s | %d | %s | %s |"
                   % (title, doc, level, eff, got, n, status, link))
    out.append("")
    out.append("「待核」= 试过但没能在官方页面逐字核实，字段留空。这类条目在判定里只会产出"
               " `UNKNOWN`，不会产出 `NOT_FOUND`——库里没有 ≠ 世上没有。")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--readme", default="README.md")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    rows = load(Path(args.data_dir))
    if not rows:
        print("data/regulations/ 为空")
        return 1
    table = render(rows)

    if not args.write:
        print(table)
        return 0

    readme = Path(args.readme)
    text = readme.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        print("README 里没有 %s / %s 标记块" % (BEGIN, END))
        return 1
    new = pattern.sub(BEGIN + "\n" + table + "\n" + END, text)
    readme.write_text(new, encoding="utf-8")
    print("已更新 %s（%d 部法规）" % (readme, len(rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
