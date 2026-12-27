# 发布与收录：待提交物料

**当前状态：没有发布。** 本文件是待提交内容的清单与文案，不含任何「已发布」的陈述。
PyPI、Hugging Face、GitHub、awesome 清单、MCP 目录、Show HN 全部需要账号，由项目作者本人执行。

不要在这种地方自我感动：发布这件事的失败模式不是「文案不好」，是「发了但没人点」。所以下面每一项都配一条可判定的完成判据。

---

## 0. 发布前必须过的四道门

```bash
python -m pytest tests -q                      # 单测全绿
fincite validate --data-dir data --strict --deep   # 数据达到发布标准（pending 条目会让它非 0 退出）
fincite linkcheck --data-dir data              # 所有 source_url 可点开
python tests/test_no_internal_terms.py         # 黑名单 0 命中
```

四道门全过才能发。任何一道红着发出去，第一天就会有人在 issue 里贴你的漏洞，那比没人看更伤。

发布前另做一次人工自查（脚本查不出来的）：

- [ ] `git log` 里没有真实姓名、真实邮箱、单位邮箱后缀。提交者身份用个人邮箱或 GitHub noreply 地址。
- [ ] 仓库里没有绝对路径（`C:\Users\<真实用户名>\...`）、没有 IDE 配置文件、没有 `.env`。
- [ ] `data/evidence/raw/` 里的抓取文件不含登录态 Cookie、不含带 token 的 URL。
- [ ] README 首屏两行英文+中文原样保留，没有加形容词。

---

## 1. GitHub 仓库

**仓库名**（不要用长名，搜索里会被截断）：

```
fincite
```

**About 一句话**（英文，GitHub 搜索按这个命中）：

```
Clause-level citation checker for Chinese financial regulations: does the document number exist, is that clause still in force, is the quote verbatim?
```

**Topics**（最多 20 个，按搜索密度排）：

```
citation-verification  hallucination  grounding  rag  attribution  chinese  financial-regulation  compliance  legal-tech  llm-eval  cli  python  yaml-dataset  factuality  document-number  versioning
```

**首版 release note 模板**（v0.1.0）：

```
v0.1.0 — 20 regulations, three checks, four colors.

Coverage: see the table in README (every row carries an official source_url and a retrieval date).
What it does: existence of the document number, currency of that clause as of a given date, verbatim match of the quote.
What it does not do: no legal advice, no semantic equivalence, no PDF layout parsing, no online service.

Known gaps: <list of status: pending entries, if any>.
```

---

## 2. PyPI

**状态：未发布。** 打包已就绪（`pyproject.toml`），缺的是账号与 token（本机没有任何 PyPI 凭据）。

**在 PyPI 之前的替代安装路径已生效**：v0.1.0 的 wheel 已挂在 release 资产上，一条命令可装：

```bash
pip install https://github.com/MikeWang1994/fincite/releases/download/v0.1.0/fincite-0.1.0-py3-none-any.whl
```

作者本人执行：

```bash
python -m pip install --upgrade build twine
python tools/prepare_package_data.py   # 必跑：把 data/ 复制进包内，否则 wheel 装完是空的
python -m build
python -m twine check dist/*
# 先传测试源确认渲染没问题
python -m twine upload --repository testpypi dist/*
python -m twine upload dist/*          # 正式
```

包内 `fincite/data/` 是构建期生成的副本，已 gitignore，不入库；`data/` 是唯一事实来源。忘了跑 `prepare_package_data.py` 的后果不是报错，而是用户装完第一次运行看到满屏 `UNKNOWN/no_data_loaded` —— 所以 CI 里有一道 wheel 冒烟：装出来的包必须能 `fincite validate --deep` 且通过。

**Keywords**（`pyproject.toml` 里已写，PyPI 搜索权重最高的字段之一）：

```
citation, grounding, hallucination, rag, chinese, financial, regulation, compliance, verification
```

**PyPI 摘要**（summary 字段，长摘要用 README）：

```
Check Chinese financial regulation citations clause by clause: does the document number exist, is it still in force, is the quote verbatim?
```

发布后必须实测一次干净环境安装：

```bash
python -m venv /tmp/fc && /tmp/fc/bin/pip install fincite && /tmp/fc/bin/fincite list
```

包内 `data/` 必须随包分发（`MANIFEST.in` 与 `pyproject.toml` 的 package-data 已配）。这一步最容易漏，漏了就是「装上了但没有数据」，第一次体验直接归零。

---

## 3. Hugging Face

**状态：未上传。** 数据集导出用仓库自带脚本：

```bash
python tools/export_dataset.py --data-dir data --out dist/hf
```

产出 `dist/hf/dataset.jsonl` 与 `dist/hf/README.md`（dataset card）。

作者本人执行：

```bash
python -m pip install huggingface_hub
huggingface-cli login
huggingface-cli upload MikeWang1994/fincite-bench dist/hf . --repo-type dataset
```

**数据集卡片首段文案**（`tools/export_dataset.py` 生成的卡片里已包含，此处为定稿原文）：

```
fincite-bench: Chinese financial regulation clauses with official sources.

Each row is one clause: reg_id, clause_id, text (verbatim excerpt), doc_number,
issuer, level, effective_from, effective_to, source_url, retrieved_at, status.

Every row carries the official URL it was transcribed from and the date it was retrieved.
Rows that could not be verified against an official page are marked status=pending and
carry empty values — they are kept deliberately, so that downstream users can see what is
NOT covered instead of assuming full coverage.

License: data CC BY 4.0. Source documents remain the property of their issuing authorities.
```

**Space 演示**（可选，优先级低于数据集）：一个 Gradio 页面，输入框贴一段文本，调用 `fincite check` 出四色表。没有 GPU 需求。

---

## 4. awesome 清单三连

**状态：未提交。** 三个 PR 各一条，格式照各清单的现有条目风格，不要自创格式。

### 4.1 awesome-llm-eval

```
- [fincite](https://github.com/MikeWang1994/fincite) - Clause-level citation checker for Chinese financial regulations: verifies document numbers, clause currency as of a date, and verbatim quote match, with an official source link per line.
```

### 4.2 awesome-RAG

```
- [fincite](https://github.com/MikeWang1994/fincite) - Grounding check for RAG output that cites Chinese financial regulations: flags non-existent document numbers, superseded clauses, and paraphrased quotes. CLI + MCP.
```

### 4.3 awesome-chinese-llm

```
- [fincite](https://github.com/MikeWang1994/fincite) - 中文金融法规条款级引用校验器：判断文号是否存在、该条在指定日期是否有效、引文是否逐字一致，每行附官方原文链接。
```

**PR 描述模板**（三个通用，只改首句）：

```
Adds fincite, a CLI that checks citations to Chinese financial regulations at clause level.

Why it fits this list: existing tools answer "is the answer supported by the context";
this one answers "does the document number exist, is that clause still in force, is the
quote verbatim" — a different failure mode that RAG/eval work routinely misses.

Data: 20 regulations, every entry carries the official source_url and retrieval date.
No service, no key, runs offline: `pip install -e . && fincite check draft.md`.

If the entry format is wrong, tell me the exact format and I will fix it rather than argue.
```

**判据：三个 PR 已提交且未被关闭。** 被拒就按维护者要求改格式重提，不改立场。

---

## 5. MCP 目录

**状态：未提交。** `fincite mcp` 已实现 stdio JSON-RPC，暴露 `check_citations` 与 `verify_citation` 两个工具。

客户端配置（Claude Desktop / 任意 MCP 客户端通用）：

```json
{
  "mcpServers": {
    "fincite": {
      "command": "fincite",
      "args": ["mcp", "--data-dir", "/absolute/path/to/fincite/data"]
    }
  }
}
```

**提交到 mcp.so / Smithery / MCP 社区清单时的描述文案**：

```
fincite — verify citations to Chinese financial regulations, clause by clause.

Tools:
  check_citations(text, as_of)  → per-citation verdict: VERIFIED / STALE / NOT_FOUND / UNKNOWN,
                                  with the official source URL and retrieval date for each line.
  verify_citation(doc_number|title, clause, quote, as_of) → single-citation verdict.

Why an LLM client needs it: models confidently cite Chinese financial regulations with
document numbers that never existed and clause numbers that were superseded years ago.
fincite turns that into a mechanical check instead of a vibe check. Offline, no API key.
```

---

## 6. Show HN / 社区帖

**状态：未发。** 标题用钩子句，不用项目名——项目名在第一行没有信息量。

标题候选（选一个，不要三个都发）：

```
Show HN: I built a checker that tells you if a cited Chinese regulation clause actually exists and is still in force
```

```
Show HN: Chinese LLMs cite financial regulations with document numbers that don't exist. I made a checker.
```

正文骨架（务实版，不超过 400 字）：

```
Models writing about Chinese financial compliance produce citations that look right and are wrong:
document numbers that never existed, clause numbers from versions superseded two years ago,
quotes that are close but not verbatim. The usual eval question — "is the answer supported by
the retrieved context" — does not catch any of this, because the retrieved context is often the
model's own hallucinated citation.

fincite does three mechanical checks against a structured table of 20 high-frequency regulations:
document number exists; clause in force as of a given date; quote verbatim.

Design choices worth arguing about:
- No semantic equivalence. A paraphrased quote is NOT a pass, it is UNKNOWN. Guessing is worse than admitting ignorance here.
- Unknown is a first-class output. If our data cannot verify a citation, the answer is UNKNOWN, never "probably fine".
- Every row carries the official URL and the retrieval date, and CI checks those links weekly. If a link dies, the row gets downgraded, not quietly kept.

Limits: 20 regulations, Chinese only, clause-level excerpts not full texts, no legal advice.
Repo: https://github.com/MikeWang1994/fincite. Data is CC BY 4.0. Tell me which regulation you actually need next.
```

---

## 7. 提交顺序（按性价比）

| 顺序 | 动作 | 耗时 | 为什么排这个位置 |
|---|---|---|---|
| 1 | GitHub 仓库 + topics + 首版 release | 30 min | 其它所有链接都指向它，先有落地页 |
| 2 | 三个 awesome PR | 40 min | 最稳的被动流量，且不依赖任何算法推荐 |
| 3 | PyPI | 30 min | `pip install` 是可复现的最低门槛，没有它别人不会跑 |
| 4 | HF 数据集 | 40 min | 吃站内搜索，且能被评测框架直接注册 |
| 5 | MCP 目录 | 30 min | 当前最高效的免费入口，LLM 客户端用户会主动找 |
| 6 | Show HN / 社区帖 | 20 min | 一次性流量，放在有前五项兜底之后发 |

**不要做的**：发到工作相关的群、找同事捧场、让熟人 star。这些动作换不来真实用户，只会让仓库的 star 来源不可解释。
