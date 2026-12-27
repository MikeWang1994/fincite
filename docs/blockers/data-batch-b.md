# 批B：部门规章与规范性文件 — 阻塞与留痕说明

- 抓取日期：2026-12-27
- 候选数量：11；verified：11；pending：0；条款总数：67
- 来源仅限 gov.cn / pbc.gov.cn / nfra.gov.cn / csrc.gov.cn，未使用法律数据库、律所解读、百科、公众号。

## 阻塞 / 待核事项

本批无阻塞项（11 部全部通过自检：YAML 可解析、verified 必要字段齐全、clause text 为 raw 子串、source_url 全部 200）。

## 需下游知悉的口径说明

1. **nfra-related-party-2022**：该办法经《国家金融监督管理总局关于修改部分规章的决定》（国家金融监督管理总局令2025年第4号，2025-05-15 公布并施行）第一次修正。`source_url` 采用 2025 年国务院公报合并页面（信托公司管理办法、信托公司股权管理暂行办法、本办法三部同页），raw 仅截取本办法修正后文本；`doc_number` 保留原公布文号「中国银行保险监督管理委员会令2022年第1号」，`effective_from` 保留原施行日 2022-03-01，修正在 `notes` 注明。
2. **nfra-wealth-2018**：附则第八十条废止文件清单较长，条文仅录施行首句「本办法自公布之日起施行。」；完整废止文号清单见 `data/evidence/raw/nfra-wealth-2018.txt` 第八十条，已在 YAML `notes` 注明。
3. **pbc-account-2003**：附则第七十一条废止的 1994 年《银行账户管理办法》未载文号，`supersedes` 留空，沿革见 `notes`。
4. **pbc-credit-reporting-2021、pbc-interbank-bond-reg-2009、nfra-large-exposure-2018**：附则未列被替代旧规章，`supersedes` 留空。
5. **nfra-capital-2023**：附则列明同时废止 5 件配套规章/规范性文件，`supersedes` 已按原文文号逐条录入；其余不一致文件以本办法为准。
6. 各规章 `supersedes` 均照录附则原文文号体例（令号 / 银发 / 银监发 / 银保监发），未自行统一格式。

## 临时抓取脚本

- 抓取与校验脚本位于 agent 工作区，未写入本仓库；`data/evidence/raw/` 下仅保留 11 份对应原始文本。
