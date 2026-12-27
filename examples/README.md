# fincite 示例

四个可直接运行的样例文本，覆盖四色判定中的三种典型结论。

## 跑法

在仓库根目录下（已安装 fincite，或用 `python -m fincite`）：

```bash
# VERIFIED：命中现行有效条目
python -m fincite check examples/demo_verified.txt --as-of 2026-12-27 --format json

# STALE：基准日早于生效日
python -m fincite check examples/demo_stale.txt --as-of 2024-01-01 --format json

# NOT_FOUND：库内无此法规
python -m fincite check examples/demo_not_found.txt --as-of 2026-12-27 --format json

# 裸条款：不抽取、不判定
python -m fincite check examples/demo_unknown.txt --as-of 2026-12-27 --format table
```

数据目录解析顺序：`--data-dir` > 环境变量 `FINCITE_DATA_DIR` > 包内 `data/`。

## 判定边界（避免误用）

- **只做字面比对**：不做语义等价、同义改写识别、繁简自动折算。引文与条文必须规范化后逐字全等。
- **省略号**：引文含 `……` 或 `...` 时，`verbatim` 判为 `null`（无法字面比较），不判 false。
- **四色只看存在性 + 时效性**：逐字不一致不改变四色，只令 `ok=false` 并在 `reasons` 给 `verbatim_mismatch`。
- **待核条目（pending）**：判 `UNKNOWN/data_pending`，不会因为「库里没有」就判 NOT_FOUND。
- **空数据目录**：所有引用降级为 `UNKNOWN/no_data_loaded`，不猜。
- **裸条款**：无书名、无文号的「第 X 条」不抽取，仅在 table 脚注计数提示。
