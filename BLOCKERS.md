# BLOCKERS

本文件记录 `fincite` v0.1.0 交付时**已知未解决**的问题与**故意保留**的减法。分片原始记录在 `docs/blockers/`，此处是合并后的正式版，按"影响判断的顺序"排。

采集与核验日期：2026-12-27。

---

## 一、数据侧：2 部法规为「待核」，无条款

这两条不是抓取失败，是**主动不收**。判定标准只有一条：能否在允许的官方域名内拿到可逐字自证的现行版本全文。拿不到就不编。

| reg_id | 法规 | 状态 | 原因 |
|---|---|---|---|
| `npc-commercial-bank` | 中华人民共和国商业银行法 | pending | 2015 年修正版全文在允许域名内无干净 HTML。国家金融监督管理总局页面为前端渲染，抓下来是空壳；其提供的 PDF 文本层把公布原文的全角逗号提取成半角（全角逗号 0 个），字符无法逐字自证。npc.gov.cn、gov.cn 只有修改决定或旧版释义页。 |
| `npc-cyber-security` | 中华人民共和国网络安全法 | pending | 2025 年修正后全文同样无干净 HTML。gov.cn 仅公布《全国人民代表大会常务委员会关于修改〈中华人民共和国网络安全法〉的决定》，不是合并后全文；全国人大公报 PDF 的文本层有同样的全角逗号转半角问题。 |

这两条在数据目录里的具体形态：YAML 保留 `reg_id / title / issuer / level`，把 `doc_number / effective_from / source_url / retrieved_at / clauses` **全部置空**，`status: pending`。后果是任何引用这两部法规的输入都会判 `UNKNOWN / data_pending`，而不是 `VERIFIED` 也不是 `NOT_FOUND` —— 让使用者看见"这部我没核过"，而不是给一个假结论。

`validate --strict` 会因此退出码 1。这是设计意图：**有待核条目就不算可发布状态**。

解除条件：找到允许域名内的现行版本 HTML 全文，或允许使用带字符保真保证的官方 PDF 提取源。若拿到，按 `docs/SCHEMA.md` 补条款、跑 `validate --deep`、补 `data/evidence/` 留痕即可，无需改代码。

## 二、代码侧：契约未规定但实现必须选边的地方

契约 `docs/SCHEMA.md` 是唯一事实来源。以下四处是契约留白处的实现取舍，**不是 bug**，改动前请先改契约：

1. **`no_data_loaded`（新增 reason）** —— 契约第 4 节的 reason 枚举里没有这一项。数据目录为空或未加载时，判 `UNKNOWN / no_data_loaded`，不判 `NOT_FOUND`。"我没有数据"和"库里没有这条"是完全不同的结论，前者不该冒充后者。
2. **`bare_clauses`（extra 字段）** —— 6.1 的 summary 未列该字段。额外输出"裸条款引用"（只写"第三条"不写法规名）的计数，供表脚注使用。
3. **pending 条目的 `checks.exists = true`** —— 契约未规定 pending 时 `exists` 取值。按"是否在注册表里命中标题或文号"的字面口径给 true；条目存在但不可用，靠 `status: UNKNOWN + data_pending` 表达。
4. **引文含省略号时 `verbatim = null`** —— 引文里有 `……` 或 `...` 时无法做字面全文比对，记 null（"无法比较"），不记 false（"比较了，不一致"）。

## 三、未实跑项（写了但没在真实环境验证过的）

| 项 | 状态 | 说明 |
|---|---|---|
| `.github/workflows/ci.yml` | **已实跑** | 2026-12-27 首次推送后，`d935914` / `a01e17d` / `5842335` / `fb64177` 四次提交的 Actions 全部 `success`（pytest 3.10+3.12、`validate --deep`、INDEX 新鲜度、wheel 冒烟、黑名单）。 |
| `.github/workflows/link-check.yml` | **已启用** | 周更坏链检查，失败自动开 issue；下一次定时触发见 Actions 页面。本机 `linkcheck` 已跑：20 条全部 200。 |
| `tools/prepare_package_data.py` | 已验证 | 本机跑过完整链路：`prepare_package_data.py` → `python -m build` → 干净 venv 装 wheel → `fincite validate --deep` 0 错误、`fincite list/check` 正常。wheel 内 22 个法规 YAML + 22 份 raw 原文快照齐全，装完开箱可用。 |
| GitHub 仓库 | **已发布** | `https://github.com/MikeWang1994/fincite`（公开、topics 已设、首版 release `v0.1.0`）。推送走 REST API（本机 `github.com:443` 被重置），因此远端提交 sha 与本地不同，详见第五节。 |
| PyPI / Hugging Face / awesome 清单 / MCP 目录 | **均未提交** | PyPI：本机无任何 PyPI 凭据（无 `.pypirc`、无 `PYPI_TOKEN`），`pypi.org` 网络可达，只差 token。Hugging Face：本机 `huggingface.co` 连接被重置（curl 返回 000），即使有 token 也传不上去，需换网络。awesome 清单 / MCP 目录 / Show HN：要你的账号身份去提 PR 与发帖。物料与命令见 `docs/PUBLISHING.md`，**没有任何"已发布"陈述**。 |
| v0.1.0 wheel 资产 | **已上传** | `fincite-0.1.0-py3-none-any.whl` 挂在 release `v0.1.0` 下，`pip install <asset url>` 可直接装；已在干净 venv 只装 wheel 验证：`fincite validate --deep` 条目 22 / 错误 0 / 警告 2，`fincite list` 正常。 |

## 三之二、实测记录（2026-12-27，Windows / Python 3.12.5）

| 命令 | 结果 |
|---|---|
| `pytest tests -q` | 40 passed |
| `fincite validate --data-dir data --deep` | 条目 22；错误 0；警告 2（两条 pending），exit 0 |
| `fincite validate --data-dir data --strict` | exit 1（有 pending 即未达发布线，符合设计） |
| `fincite linkcheck --data-dir data` | 20 条全部 OK 200，exit 0 |
| `fincite index --build` + `git status` | INDEX.yaml 无差异，索引是新鲜的 |
| `fincite check examples/readme_demo.txt --as-of 2026-12-27` | 5 条引用：VERIFIED / NOT_FOUND(title) / VERIFIED / UNKNOWN(data_pending) / NOT_FOUND(doc_number) |
| 同上换 `--as-of 2024-06-01` | 第 3 条变 `STALE / not_yet_in_force`，同一引用两个基准日两种结论 |
| `fincite verify ... --quote 被改写 --json` | `status VERIFIED / ok false / verbatim_mismatch`，退出码 3 |
| 干净 venv 装 wheel 后 `fincite validate --deep` | 0 错误（证明包内数据自足） |

## 四、已知限制（能力边界，不是缺陷）

- **只做机械比对，不做语义判断。** 改写了同义但不等字的引文，会判 `verbatim_mismatch`。这是刻意的：金融合规场景里"意思差不多"和"原文如此"必须分开。
- **只覆盖 22 部法规、124 条条款。** v1 的取舍是"少而准"，不是"多而糊"。高频法规之外的引用会判 `not_in_registry`，这个结论的语义是"本次核验范围外"，不是"不存在"。
- **条款级，不是段落级。** 引用"第X条第二款"会归一化到"第X条"再比对；款、项级别的细分不在 v1 范围。
- **不做法律意见。** 工具回答的是"这条引用在文本上是否成立"，不回答"这个业务是否合规"。`README.md` 的"它不做什么"五条已明确。
- **中文限定。** 文号抽取、条款体例、全角标点规范化都是按中文法规文本写的，不适用于英文法规或其他语种。

## 五、发布状态与推送方式（2026-12-27）

- 已发布：`https://github.com/MikeWang1994/fincite`（公开仓库、topics 已设、首版 release `v0.1.0`）。
- **推送方式不是 `git push`**：这台机器上 `github.com:443` 被重置（`git push` 报 `Connection was reset`），`api.github.com` 可用，故历史是用 GitHub REST Git Data API 逐 blob/tree/commit 推上去的。后果：**远端各提交 sha 与本地不同**（内容、作者、提交信息一致，只是对象重算）。以后在有直连网络的机器上更新，建议重新 `git clone` 一份作为工作副本。
- 仍未发布：PyPI、Hugging Face 数据集、三个 awesome 清单 PR、MCP 目录、Show HN——都需要另外的账号或 token；物料见 `docs/PUBLISHING.md`。

## 六、下游衔接说明（给 harness 等调用方）

1. `npc-commercial-bank` 与 `npc-cyber-security` 未纳入题库锚点。引用它们的题会得到 `UNKNOWN / data_pending`，判分时 `ref` 应记 null 而非 0。
2. `data/INDEX.yaml` 由 `fincite index --build` 生成，CI 会在索引不新鲜时失败。新增或修改法规后必须重建。
3. 跨仓库契约测试 `tests/test_cross_repo_contract.py` 读取 `../harness/datasets/questions.yaml`。该文件现在存在，用例已从 skip 转为实际执行并通过。它同时兼容题库顶层为「裸列表」与「字典」两种形态。
4. `supersedes` 字段照录各法规附则原文的文号体例（令号 / 银发 / 银监发 / 银保监发），**未自行统一格式**。拿它做字符串匹配时要先规范化。个别法规附则未列被替代文件（如 `pbc-credit-reporting-2021`、`pbc-interbank-bond-reg-2009`、`nfra-large-exposure-2018`），`supersedes` 留空，沿革写在 `notes`。
5. `nfra-related-party-2022` 的文号与施行日是 2022 年初次公布时的值，2025 年的修正写在 `notes`；`source_url` 指向 2025 年国务院公报合并页（三部规章同页），raw 仅截取本办法修正后文本。做版本判断时需读 `notes`。
6. `nfra-wealth-2018` 附则第八十条的废止文件清单很长，条款正文只录了施行首句，完整清单在 `data/evidence/raw/nfra-wealth-2018.txt`。
