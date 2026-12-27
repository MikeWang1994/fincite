# code-core 阻塞项与遗留说明

> 只记代码核心任务自己的阻塞；其他任务的交付物问题记在各自 blockers。

## 1. 黑名单扫描边界（无遗留阻塞）

- `docs/SCHEMA.md` 是契约文件、`CONTRIBUTING.md` 属发布物料任务，均不在本任务交付范围，
  本任务未修改。本任务产出的包代码、测试、fixtures、examples 已按 `blacklist/terms.txt` 自查，
  0 命中；全仓 `test_no_internal_terms.py` 当前通过。

## 2. 契约留白处的实现取舍（不影响契约字段名，已在代码注释与 examples/README 注明）

- `no_data_loaded`：契约第 4 节未列该 reason，按任务 hint 实现——数据目录为空时判
  `UNKNOWN/no_data_loaded`，不判 NOT_FOUND。
- `bare_clauses`：6.1 的 summary 未列该字段，额外输出裸条款计数（table 脚注同源）。
- pending 条目 `checks.exists = true`：标题/文号确在库内命中；契约未规定 pending 时 exists
  取值，此处按「是否命中注册表」字面口径给 true。
- 引文含省略号（`……` / `...`）时 `verbatim = null`：无法字面比较，不判 false。

## 3. 打包前待办（不在代码任务内）

- 根目录 `README.md` 由作者撰写；`pyproject.toml` 已声明 `readme = "README.md"`，
  补齐前 `python -m build` 会告警。

## 4. 未实跑项

- `linkcheck` 需联网，本机未实跑；实现走 stdlib `urllib`，HEAD 失败退 GET，超时 15s，
  UA `fincite/0.1.0`，坏链退出码 1。
- 跨仓库契约用例 `tests/test_cross_repo_contract.py` 读取 `../harness/datasets/questions.yaml`，
  文件当前不存在，pytest skip；两仓库齐全后自动生效。
