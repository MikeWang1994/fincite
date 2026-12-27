"""把 data/regulations/*.yaml 导出成 Hugging Face 数据集目录（JSONL + dataset card）。

为什么单独写一个脚本而不是塞进 CLI：数据集导出只在发布时跑一次，属于「发布工具」而不是
「日常工具」，放进 CLI 会让 `fincite --help` 变长而没有增加日常价值。

用法：
    python tools/export_dataset.py --data-dir data --out dist/hf
    python tools/export_dataset.py --data-dir data --out dist/hf --include-pending

输出：
    dist/hf/dataset.jsonl   一行一个条款（clause 粒度），便于检索与评测直接消费
    dist/hf/regulations.jsonl  一行一部法规（法规粒度，含 coverage 摘要）
    dist/hf/README.md       dataset card
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

CARD = """---
license: cc-by-4.0
language:
  - zh
task_categories:
  - text-retrieval
  - question-answering
pretty_name: fincite-bench
size_categories:
  - n<1K
source_datasets:
  - original
---

# fincite-bench：中文金融法规条款级结构化数据

每一行是一个条款：`reg_id`、`clause_id`、`text`（逐字摘录）、`doc_number`、`issuer`、`level`、
`effective_from`、`effective_to`、`source_url`、`retrieved_at`、`status`。

## 为什么这个数据集有用

大模型写中文金融合规内容时，引文看起来对、实际错的三种方式：文号不存在、条款来自已被替代的旧版本、
引文接近但不是原文。要判这三种错，需要的正是这张表：文号 -> 版本 -> 条款原文 -> 官方链接。

## 数据来源与自证

- 每一条都带 `source_url`（官方页面）与 `retrieved_at`（抓取日）。任何人都能点开原文逐字核对。
- `status=pending` 的行是**故意保留**的：它们表示「我们尝试过但没能核实」。字段留空是为了让下游看见
  覆盖边界，而不是把缺口藏起来当成全量。
- 坏链由 CI 每周检查，死的链接对应条目会被降级为 pending，而不是悄悄留着。

## 字段

| 字段 | 含义 |
|---|---|
| `reg_id` | 法规稳定标识，ASCII kebab-case，由机构+主题+年份构成，不由文号派生 |
| `clause_id` | 条款号，与官方体例一致（`第十二条`、`第十二条第二款`） |
| `text` | 条文正文逐字摘录，标点不改 |
| `doc_number` | 文号，官方原文写法 |
| `issuer` | 发布机构官方全称 |
| `level` | 法律／行政法规／部门规章／规范性文件／司法解释 |
| `effective_from` / `effective_to` | 生效日／失效日，`YYYY-MM-DD`；失效日空表示截至抓取日未见废止 |
| `source_url` | 官方原文页面 |
| `retrieved_at` | 抓取日 |
| `status` | `verified`（已核实）或 `pending`（待核，字段留空） |

## 用法

```python
from datasets import load_dataset
ds = load_dataset("MikeWang1994/fincite-bench", split="train")
verified = ds.filter(lambda r: r["status"] == "verified")
```

## 不做的事

- 不做法律意见。`effective_to` 为空不等于法律上一定有效，只是「截至抓取日没查到废止」。
- 不做语义等价。`text` 用于字面比对，改写过的引文在与本数据集比对时应当判不一致。
- 不做全量覆盖。这是高频法规的条款级摘录，不是法规全文库。

## 许可

数据 CC BY 4.0。原始法规文本的著作权归发布机关，本数据集只做结构化摘录并链接指回官方页面。
"""


def load_regs(data_dir: Path):
    regs = []
    for path in sorted((data_dir / "regulations").glob("*.yaml")):
        with path.open(encoding="utf-8") as fh:
            regs.append(yaml.safe_load(fh) or {})
    return regs


def main() -> int:
    ap = argparse.ArgumentParser(description="export fincite data as a Hugging Face dataset directory")
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--out", default="dist/hf")
    ap.add_argument("--include-pending", action="store_true",
                    help="把 status=pending 的法规也导出（默认导出，因其字段为空仅占位）")
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    regs = load_regs(data_dir)
    if not regs:
        print(f"没有在 {data_dir / 'regulations'} 下找到任何 YAML，先补数据再导出。")
        return 1

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    clause_rows = []
    reg_rows = []
    for reg in regs:
        if reg.get("status") == "pending" and not args.include_pending:
            continue
        base = {
            "reg_id": reg.get("reg_id", ""),
            "doc_number": reg.get("doc_number", ""),
            "title": reg.get("title", ""),
            "issuer": reg.get("issuer", ""),
            "level": reg.get("level", ""),
            "effective_from": reg.get("effective_from", ""),
            "effective_to": reg.get("effective_to", ""),
            "source_url": reg.get("source_url", ""),
            "retrieved_at": reg.get("retrieved_at", ""),
            "status": reg.get("status", ""),
        }
        clauses = reg.get("clauses") or []
        reg_rows.append({**base, "clause_count": len(clauses)})
        for clause in clauses:
            clause_rows.append({
                **base,
                "clause_id": clause.get("clause_id", ""),
                "text": clause.get("text", ""),
                "clause_effective_from": clause.get("effective_from") or base["effective_from"],
                "clause_effective_to": clause.get("effective_to") or base["effective_to"],
                "clause_source_url": clause.get("source_url") or base["source_url"],
            })

    with (out_dir / "dataset.jsonl").open("w", encoding="utf-8") as fh:
        for row in clause_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (out_dir / "regulations.jsonl").open("w", encoding="utf-8") as fh:
        for row in reg_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    verified = sum(1 for r in regs if r.get("status") == "verified")
    pending = len(regs) - verified
    card = CARD
    card += f"""
## 快照

- 导出于 {today}
- 法规 {len(regs)} 部（verified {verified} / pending {pending}）
- 条款 {len(clause_rows)} 条
"""
    (out_dir / "README.md").write_text(card, encoding="utf-8")

    print(f"导出完成：{out_dir}")
    print(f"  法规 {len(regs)} 部（verified {verified} / pending {pending}）")
    print(f"  条款 {len(clause_rows)} 条")
    print("  下一步（需账号，作者本人执行）：huggingface-cli upload MikeWang1994/fincite-bench "
          f"{out_dir} . --repo-type dataset")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
