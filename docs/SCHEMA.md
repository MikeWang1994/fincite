# fincite 数据与接口契约 v0.1

本文件是工程的唯一事实来源。数据文件、引擎、CLI、以及外部调用方（评测 harness 的判分器）都按本契约实现。
任何与本契约不一致的实现视为缺陷。

## 0. 铁律

1. 每一条法规数据必须能被任何人点开官方原文逐字自证。字段 `source_url` + `retrieved_at` 缺一即无效。
2. 无法从官方页面核实的字段一律留空（`""` / `null` / `[]`），法规级 `status` 置为 `pending`（对外显示为「待核」）。
3. 严禁编造文号、条款号、条文正文、生效日期、失效日期、替代关系。宁可少一条数据，不可多一条假数据。
4. 仓库内不得出现任何单位名称、内部系统名、项目代号、内网域名。命名一律使用 `regulations` / `clauses` / `citations` / `effective_from` 这类中性词。<!-- allow:internal-term-mention -->
5. 「逐字一致」是字面比较，不做语义等价、不做同义改写识别、不做繁简自动折算。

## 1. 标识符约定

| 名称 | 形态 | 规则 | 示例 |
|---|---|---|---|
| `reg_id` | ASCII kebab-case，`[a-z0-9-]+` | 由「发布机构短码 + 主题 + 年份」构成，**不由文号派生**（文号会随修订变化） | `pbc-account-2003`、`npc-commercial-bank`、`nfra-capital-2023` |
| `clause_id` | 中文，与官方条文体例一致 | `第十二条`、`第十二条第二款`、`附件1-第三条` | `第十二条` |
| citation ref | `<reg_id>#<clause_id>` | 无条款级引用时只写 `reg_id` | `pbc-account-2003#第十二条` |

发布机构短码（只允许这些，出现新机构时先扩本表）：`npc`（全国人大及其常委会）、`statecouncil`（国务院）、`pbc`（中国人民银行）、`nfra`（国家金融监督管理总局，含其前身机构发布的现行有效文件）、`csrc`（中国证监会）、`samr`（市场监管总局）、`other`。

## 2. 法规 YAML

路径：`data/regulations/<reg_id>.yaml`，一部法规一个文件，UTF-8，2 空格缩进。

```yaml
reg_id: pbc-account-2003
doc_number: "中国人民银行令〔2003〕第 5 号"      # 官方原文写法，全角方括号，逐字照录；核不到则 ""
title: "人民币银行结算账户管理办法"              # 与官方标题完全一致；核不到则 ""
title_aliases: ["银行账户管理办法"]              # 可选，社区俗称，用于文本抽取
issuer: "中国人民银行"                          # 官方机构名
level: "部门规章"                               # 法律／行政法规／部门规章／规范性文件／司法解释
effective_from: "2003-09-01"                    # YYYY-MM-DD；核不到则 ""
effective_to: ""                                # YYYY-MM-DD 或 ""（现行有效）
status: verified                                # verified | pending
supersedes: []                                  # 被本文件废止/替代的文号列表（字符串）
source_url: "https://www.gov.cn/..."            # 官方页面，必须可点开
retrieved_at: "2026-12-27"                      # 抓取日 YYYY-MM-DD
evidence_file: "data/evidence/pbc-account-2003.md"   # 抓取留痕，见第 5 节；无则 ""
notes: ""                                       # 修订沿革等，一句话
clauses:
  - clause_id: "第十二条"
    text: "……"                                  # 逐字照录，标点不改
    effective_from: "2003-09-01"               # 可选，条款级生效日；空则继承法规级
    effective_to: ""                            # 可选
    source_url: ""                              # 可选，条款级单独链接
    retrieved_at: ""
```

字段硬性规则：

- `status: verified` 的必要条件：`doc_number`、`title`、`issuer`、`level`、`effective_from`、`source_url`、`retrieved_at` 全部非空，且 `clauses` 至少 1 条。
- `status: pending` 时：`doc_number`、`effective_from`、`source_url`、`retrieved_at`、`clauses` 必须为空/空列表；`title` 可保留（仅作占位，引擎不得据 pending 数据给出任何肯定结论）。
- `text` 必须是官方页面的连续原文。跨段时用 `\n` 连接，不做删节；有删节必须在 `notes` 注明「原文含省略，未录入」。
- `level` 只取上表五个值之一。

## 3. 索引

`data/INDEX.yaml` 由命令生成，不手改：

```bash
fincite index --build
```

格式：

```yaml
generated_at: "2026-12-27"
count: 20
verified: 14
pending: 6
regulations:
  - reg_id: pbc-account-2003
    title: "人民币银行结算账户管理办法"
    doc_number: "..."
    level: "部门规章"
    effective_from: "2003-09-01"
    effective_to: ""
    status: verified
    path: "data/regulations/pbc-account-2003.yaml"
```

引擎加载数据时以 `data/regulations/*.yaml` 为准（glob），`INDEX.yaml` 只用于人读与覆盖率统计，缺失不影响运行。

## 4. 四色判定

判定对象是「一条引用」：可只含文号，也可含「文件名 + 条款号」，也可再带一段引文。

三个独立检查项：

| 检查项 | 字段 | 取值 | 依据 |
|---|---|---|---|
| 存在性 | `exists` | `true` / `false` / `null` | 文号是否命中库内 `doc_number`（规范化后全等），或标题是否命中 `title`/`title_aliases` |
| 时效性 | `in_force` | `true` / `false` / `null` | 基准日 `as_of` 是否落在 `[effective_from, effective_to]`（两端含） |
| 逐字一致性 | `verbatim` | `true` / `false` / `null` | 引文与 `clauses[].text` 规范化后是否全等；未给引文时为 `null` |

四色 `status` 只反映「存在性 + 时效性」，**逐字不一致不改变四色**，只令 `ok=false` 并在 `reasons` 中给 `verbatim_mismatch`。理由：逐字不一致是引文问题，不是条目问题。

判定优先级（自上而下，命中即返回）：

1. 引用串解析不出文号也解析不出可识别的法规名 → `UNKNOWN`，reason `parse_failed`。
2. 命中的法规 `status: pending`（数据待核）→ `UNKNOWN`，reason `data_pending`。**不得**因为「库内没有」就说 NOT_FOUND。
3. 文号或标题在库内无命中 → `NOT_FOUND`，reason `doc_number_not_in_registry` 或 `title_not_in_registry`。
4. 引用了条款号但该条款不在 `clauses` 中，且法规 `status: verified` → `NOT_FOUND`，reason `clause_not_found`。
5. `as_of` 早于 `effective_from` → `STALE`，reason `not_yet_in_force`。
6. `as_of` 晚于 `effective_to`（非空）→ `STALE`，reason `superseded_or_expired`，并把 `supersedes` 反查出的替代文件写入 `replacement`（能查到才写）。
7. 其余 → `VERIFIED`。

`ok` = 三个检查项中所有非 `null` 项均为 `true`，且 `status == VERIFIED`。

## 5. 抓取留痕

`data/evidence/<reg_id>.md` 是人工可审计的抓取记录，每个文件包含：

```markdown
# <reg_id>

- source_url: <官方链接>
- retrieved_at: 2026-12-27
- downloaded_file: <可选，data/evidence/raw/<reg_id>.html 或 .txt>
- page_title: <页面标题原文>

## 关键字段出处
- doc_number: 页面第 X 段「……」逐字命中
- effective_from: 页面第 X 段「……」逐字命中

## 已录入条款原文片段
> 第十二条 ……
```

留痕用于自证，不参与引擎判定。CI 每周对 `source_url` 做存活检查。

## 6. CLI 契约

包名 `fincite`，控制台入口 `fincite`，同时支持 `python -m fincite`。

### 6.1 `fincite check`

```bash
fincite check <file|-> [--as-of YYYY-MM-DD] [--format table|json|markdown|csv] [--out PATH] [--data-dir DIR] [--fail-on none|stale|not-found|unverified]
```

从自由文本中抽取全部引用串，逐条判定。未给 `--as-of` 时用**今天**（并在输出里写明用了哪天）。

JSON 输出（`--format json`，即稳定接口）：

```json
{
  "engine_version": "0.1.0",
  "as_of": "2026-12-27",
  "input": {"source": "draft.md", "chars": 1832, "sha256": "..."},
  "summary": {"total": 4, "VERIFIED": 2, "STALE": 1, "NOT_FOUND": 1, "UNKNOWN": 0, "verbatim_mismatch": 1, "ok": false},
  "items": [
    {
      "index": 1,
      "span": [120, 138],
      "quote": "《人民币银行结算账户管理办法》第十二条",
      "doc_number": "中国人民银行令〔2003〕第 5 号",
      "reg_id": "pbc-account-2003",
      "clause_id": "第十二条",
      "status": "VERIFIED",
      "ok": true,
      "reasons": [],
      "checks": {"exists": true, "in_force": true, "verbatim": null},
      "sources": [{"label": "官方原文", "url": "https://...", "retrieved_at": "2026-12-27"}],
      "replacement": null,
      "detail": {"matched_by": "title", "canonical_doc_number": "...", "canonical_title": "..."}
    }
  ]
}
```

退出码：`0` 无触发；`1` 触发 `--fail-on` 指定级别（默认 `none`，即恒 0；`stale` 指出现 STALE 或更差，`not-found` 指出现 NOT_FOUND 或更差，`unverified` 指出现任何非 VERIFIED）。参数非法或数据目录损坏用 `2`。

### 6.2 `fincite verify`

单条引用判定，供程序调用（评测判分器用它校验模型答案里的引文）：

```bash
fincite verify [--doc-number TEXT] [--title TEXT] [--clause TEXT] [--quote TEXT] [--as-of YYYY-MM-DD] [--data-dir DIR] --json
```

输出一个 item 对象（字段同 6.1 的 `items[]` 元素，外加 `engine_version`、`as_of`）。`--doc-number` / `--title` 至少给一个。

退出码：`0` VERIFIED 且 `ok`；`3` STALE/NOT_FOUND/UNKNOWN 或 verbatim 不一致（调用方可据此分流，但**不得**把它当异常）。

### 6.3 其他子命令

- `fincite validate [--data-dir DIR] [--strict]`：schema + 一致性校验。`--strict` 下 `pending` 条目也算失败（CI 用 `--strict` 得非 0 退出码时，视为数据未达发布标准）。输出人类可读的问题清单 + 末尾汇总。
- `fincite linkcheck [--data-dir DIR] [--timeout 15] [--json]`：对每个 `source_url` 发 HEAD（失败退 GET），输出存活矩阵；坏链退出码 `1`。默认只读本地数据，不发任何带请求体的请求。
- `fincite list [--data-dir DIR] [--status verified|pending] [--format table|json]`：覆盖清单。
- `fincite index --build [--data-dir DIR]`：重建 `INDEX.yaml`。
- `fincite mcp`：stdio JSON-RPC 2.0，暴露 `tools/list` 与 `tools/call`，工具名 `check_citations`（入参 `{"text": "...", "as_of": "YYYY-MM-DD"}`，返回 6.1 的 JSON）与 `verify_citation`（入参同 6.2）。单行 JSON，UTF-8，不打印日志到 stdout。

### 6.4 抽取器行为

可识别形态（同一段文本内，允许中英文标点混排）：

1. `《法规名》第十二条`、`《法规名》第十二条第二款`
2. `《法规名》（文号）第十二条`
3. `文号` 单独出现：`中债字〔2025〕63 号`、`银发〔2019〕1 号`、`中国人民银行令〔2003〕第 5 号`、`国务院令第 768 号`、`证监会公告〔2020〕12 号`
4. `根据……第 X 条` 这类无书名的裸条款引用：**不抽**（无法定位法规，抽出来只会造成假 NOT_FOUND），但要在 `--format table` 的脚注里提示「检出 N 处裸条款引用未判定」。

文号规范化：全角/半角括号、空格、`第` 字、`号` 字差异不敏感（`〔2003〕第5号` == `(2003)5号` == `〔2003〕5号`）。

## 7. 与评测 harness 的接口

1. 题库每题用 citation ref（`<reg_id>#<clause_id>`）指向本库条目；`tests/test_cross_repo_contract.py` 校验 harness 题库里的每个 ref 都能在本库解析，否则 CI 红。
2. 判分器对模型答案中的每一条引文调用 `fincite verify --json`（子进程），把 `status` / `checks` 落进判分记录。
3. fincite 不可用（未安装、数据目录缺失、命令超时）时，判分器必须记 `fincite_unavailable` 并把该维度记为 `null`，**不得**记为 0 分或正确。

## 8. 版本

`fincite/__init__.py` 导出 `__version__`，与 `pyproject.toml` 一致；契约变更必须同时改本文件与 `CHANGELOG.md`。
