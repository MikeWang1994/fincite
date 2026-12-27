# Changelog

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

本项目的"契约"是 `docs/SCHEMA.md`：数据字段、四色判定优先级、CLI JSON 字段与退出码。**契约变更必须在本文件留一条记录**，并同步 `CHANGELOG` 的版本号 —— 因为下游（如 `finharness` 判分器）按契约解析 JSON 输出。

## [0.1.0] - 2026-12-27

首个可用版本。范围严格限定在「中文金融法规的条款级引用校验」，只做 CLI，不做在线服务。

### 新增

- **三项检查**，全部基于逐字文本比对，不做语义推断：
  - 文号存在性 —— 引用的文号是否在本库注册；
  - 条款时效性 —— 该条款在指定基准日是否有效（含尚未施行、已废止两种失效形态）；
  - 引文逐字一致性 —— 给出的引文是否为条款原文的逐字子串。
- **四色判定**：`VERIFIED` / `STALE` / `NOT_FOUND` / `UNKNOWN`，优先级七条固定（`parse_failed → data_pending → not_in_registry → clause_not_found → not_yet_in_force → superseded_or_expired → VERIFIED`）。`ok` 单独表达"这条引用能不能拿去用"，与四色解耦。
- **CLI 七子命令**：`check`（整段文本抽引用后逐条核验）、`verify`（单条引用核验）、`validate`（数据自检，`--deep` 做逐字自证、`--strict` 卡待核条目）、`linkcheck`（官方链接存活）、`list`（列法规）、`index`（重建索引）、`mcp`（MCP server 入口）。
- **数据**：22 部法规、124 条条款。其中 20 部 `verified`（逐条通过"去空白后为 raw 原文子串"的机械校验，20 个官方链接全部 HTTP 200），2 部 `pending`（`npc-commercial-bank` 商业银行法、`npc-cyber-security` 网络安全法）—— 允许域名内无可逐字自证的现行版本全文，按"宁缺勿假"留空，原因见 `BLOCKERS.md`。
- **留痕**：每部法规在 `data/evidence/<reg_id>.md` 有采集记录，`data/evidence/raw/<reg_id>.txt` 有原始文本快照。条款正文是否可信，可以脱离代码单独核对。
- **文号抽取的噪声前缀清理**：剥掉「另据 / 依据 / 根据 / 按照 / 参见 / 详见 / 据 / 见 / 依 / 按 / 与 / 和 / 及」与「发文字号 / 文件编号 / 文号是 / 文号为 / 文号 / 字号 / 编号」等前缀，并要求剩余部分以「令 / 公告 / 通知 / 批复 / 函 / 发 / 字 / 规 / 办 / 决定」收尾，否则整体丢弃。没有这层清理，`文号中国人民银行令〔2003〕第5号` 会被当成文号去匹配，把正确引用误判为 `NOT_FOUND`。
- **数据目录解析顺序**：`--data-dir` > 环境变量 `FINCITE_DATA_DIR` > 包内 `fincite/data` > 源码检出根 `data/`。
- **黑名单自检**：`tests/test_no_internal_terms.py` 扫描全仓，禁止出现内部系统名、单位名称、内网域名、项目代号。扫描器支持显式豁免标记 `allow:internal-term-mention`，用于那些"本仓库不得出现内网域名"这类承诺句本身。
- **发布物料**：`docs/PUBLISHING.md` 备好 GitHub About/Topics/release note、PyPI build + twine 命令、Hugging Face dataset card 与上传命令、三个 awesome 清单的一行条目与 PR 描述、MCP 客户端配置、Show HN 标题与正文骨架，按性价比排了提交顺序。**没有提交任何一处**，全部留给仓库所有者。

### 已知问题

见 `BLOCKERS.md`。摘要：2 部法规 `pending`；契约留白处四处实现取舍（`no_data_loaded`、`bare_clauses`、pending 的 `checks.exists`、省略号引文的 `verbatim = null`）；GitHub Actions 与打包流程未在真实环境验证；Python 3.9 未实测，故要求 `>=3.10`。

### 不做

- 不做语义等价判断（改写了同义但不等字的引文照判 `verbatim_mismatch`）；
- 不做条款以下的款、项级细分；
- 不做法律意见（不回答"业务是否合规"）；
- 不做在线服务、不建索引库、不提供 API key；
- 不支持中文以外语种的法规文本。
