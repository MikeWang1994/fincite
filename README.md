# fincite

**Feed it any text that cites Chinese financial regulations. It tells you, clause by clause: does the document number exist, is that clause still in force, and is the quote verbatim — with a clickable official source for every line.**

**喂它一段引用了中国金融法规的文本，它逐条告诉你：文号存在吗、这一条现在还有效吗、引文是不是一字不差。每一行都带可点击的官方原文链接。**

---

## before / after

模型写的合规说明，左边是读起来的样子，右边是它实际的样子：

| 模型说的话 | fincite 的判定 |
|---|---|
| 根据《人民币银行结算账户管理办法》第四条，存款人应当开立基本存款账户 | `VERIFIED` — 文号真实、该条在 2026-12-27 有效、引文逐字一致 |
| 《网络数据安全管理条例》第二条界定了适用范围（基准日 2024-06-01） | `STALE` — 该条例 2025-01-01 起施行，基准日时尚未生效 |
| 依据《商业银行数据治理办法》第十五条 | `NOT_FOUND` — 库内无此文件；这类「听起来很像存在」的名字是最常见的引用幻觉 |
| 按照《中华人民共和国商业银行法》第十一条 | `UNKNOWN` — 该文件本轮未能逐字核实，标「待核」，不下结论 |
| 「……存款人应当在银行开立基本存款账户，用于办理日常转账结算和现金收付」 | `VERIFIED` 条目 + `verbatim: false` — 条款存在且有效，但这段引文不是原文（多了一个「存款人」） |

最后一行是这个工具存在的主要理由：**条目对了、引文被改了**，普通的「答案是否被上下文支持」型评测抓不到这种错。

## 安装与运行

```bash
# 还没上 PyPI，直接装 v0.1.0 的 wheel（包内含全部 22 部法规数据，装完即可用）
pip install https://github.com/MikeWang1994/fincite/releases/download/v0.1.0/fincite-0.1.0-py3-none-any.whl

# 或从源码装
git clone https://github.com/MikeWang1994/fincite && cd fincite && pip install -e .

fincite check examples/readme_demo.txt --as-of 2026-12-27
```

真实输出（本仓库 22 部数据、2026-12-27 基准日、Windows 实测）：

```
#  引文                  状态         ok   理由
1  《人民币银行结算账户管理办法》第四条  VERIFIED   yes  -
2  《商业银行数据治理办法》第十五条    NOT_FOUND  no   title_not_in_registry
3  《网络数据安全管理条例》第二条     VERIFIED   yes  -
4  《中华人民共和国商业银行法》第十一条  UNKNOWN    no   data_pending
5  银发〔2019〕1号          NOT_FOUND  no   doc_number_not_in_registry
```

把基准日换成 2024-06-01，第 3 行变成 `STALE / not_yet_in_force`——同一条引用在两个基准日给出不同结论，这是它和普通查重工具的分水岭：

```bash
fincite check examples/readme_demo.txt --as-of 2024-06-01
```

单条引文校验（供程序调用，判分器用的就是这个）：

```bash
fincite verify --title "人民币银行结算账户管理办法" --clause "第四条" \
  --quote "存款人应当在银行开立基本存款账户，用于办理日常转账结算和现金收付。" --json
```

```json
{"status": "VERIFIED", "ok": false, "reasons": ["verbatim_mismatch"],
 "checks": {"exists": true, "in_force": true, "verbatim": false},
 "sources": [{"url": "https://www.gov.cn/gongbao/content/2003/content_62368.htm",
              "retrieved_at": "2026-12-27"}]}
```

（节选：实际 JSON 还含 `reg_id`、`clause_id`、`doc_number`、`span`、`replacement`、`detail`、`engine_version`、`as_of`，完整字段见 `docs/SCHEMA.md` 第 6 节。）

退出码 `3`：条目真实存在，但引文不是一字不差。这条路径是给 CI 用的——把它挂到文档流水线上，改写过的引文会让构建失败。

## 它检查什么

| 检查项 | 判断依据 | 输出 |
|---|---|---|
| 存在性 | 文号规范化后全等命中注册表，或标题/别名命中 | `exists: true/false` |
| 时效性 | 基准日是否落在 `[effective_from, effective_to]`（两端含） | `in_force: true/false` |
| 逐字一致性 | 引文与条文正文规范化后全等（全半角、空白、标点作规整） | `verbatim: true/false/null` |

四色状态只由前两项决定，逐字不一致不改变颜色、只令 `ok=false`：

- `VERIFIED` 存在且该基准日有效
- `STALE` 存在但基准日不在有效期内（含「尚未生效」与「已废止/被替代」）
- `NOT_FOUND` 文号或标题在库内不存在，或条款号不存在
- `UNKNOWN` 解析不出、数据待核、或库内根本没数据——**不猜**

## 它不检查什么

1. **不做法律意见。** 判定是「字面比对」的结果，不是法律效力的结论。
2. **不做语义等价。** 改写过的引用一律落 `UNKNOWN` 或 `verbatim: false`，不猜「意思差不多」。
3. **不解析 PDF 版面。** 只解析引用串，不做版面还原。
4. **不覆盖全部法规。** v1 只有 20 部已核实的高频法规，其余靠 PR 补。
5. **不提供在线服务。** 只有 CLI 与 stdio MCP，没有托管 API、没有数据库。

## 数据来源与自证

每条数据都必须能被任何人点开官方原文逐字核对，这是本仓库唯一的资产：

- 每个法规条目带 `doc_number`、`source_url`、`retrieved_at`；每条条款的 `text` 是官方页面连续原文。
- `data/evidence/raw/<reg_id>.txt` 是抓取当时的原文快照；`fincite validate --deep` 会机械校验每条条款正文都是这份快照的子串——**对不上就报错，不许人工放行**。
- CI 每周跑 `fincite linkcheck`，链接死了自动开 issue。同一链接连续两周失败，该条目降级为 `待核` 并清空无法核实的字段，**不保留假数据**。
- 「待核」条目是**故意保留**的：它让覆盖边界可见，而不是把缺口藏起来。

```bash
fincite validate --data-dir data --deep     # 字段 + 逐字子串校验
fincite linkcheck --data-dir data           # 全部 source_url 存活检查
python tests/test_no_internal_terms.py      # 黑名单扫描（见「贡献规则」）
```

## 覆盖清单

<!-- coverage:begin -->
共 22 部，其中已核实 20 部（124 条条款），待核 2 部。

| 法规 | 文号 | 层级 | 生效日 | 抓取日 | 条款 | 状态 | 官方原文 |
|---|---|---|---|---|---|---|---|
| 中华人民共和国反洗钱法 | 中华人民共和国主席令第三十八号 | 法律 | 2025-01-01 | 2026-12-27 | 6 | verified | [原文](http://www.npc.gov.cn/c2/c30834/202411/t20241108_440887.html) |
| 中华人民共和国商业银行法 | — | 法律 | — | — | 0 | **待核** | — |
| 中华人民共和国网络安全法 | — | 法律 | — | — | 0 | **待核** | — |
| 中华人民共和国数据安全法 | 中华人民共和国主席令第八十四号 | 法律 | 2021-09-01 | 2026-12-27 | 6 | verified | [原文](http://www.npc.gov.cn/npc/c2/c30834/202106/t20210610_311888.html) |
| 中华人民共和国票据法 | 中华人民共和国主席令（十届第22号） | 法律 | 1996-01-01 | 2026-12-27 | 5 | verified | [原文](http://www.npc.gov.cn/npc/c2/c183/c198/201905/t20190523_8998.html) |
| 中华人民共和国中国人民银行法 | 中华人民共和国主席令第十二号 | 法律 | 2004-02-01 | 2026-12-27 | 7 | verified | [原文](https://www.gov.cn/gongbao/content/2004/content_63110.htm) |
| 中华人民共和国个人信息保护法 | 中华人民共和国主席令第九十一号 | 法律 | 2021-11-01 | 2026-12-27 | 6 | verified | [原文](http://www.npc.gov.cn/c2/c30834/202108/t20210820_313088.html) |
| 中华人民共和国证券法 | 中华人民共和国主席令第三十七号 | 法律 | 2020-03-01 | 2026-12-27 | 7 | verified | [原文](http://www.npc.gov.cn/c2/c30834/201912/t20191231_304436.html) |
| 存款保险条例 | 中华人民共和国国务院令第660号 | 行政法规 | 2015-05-01 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/zhengce/2015-03/31/content_2840827.htm) |
| 网络数据安全管理条例 | 中华人民共和国国务院令第790号 | 行政法规 | 2025-01-01 | 2026-12-27 | 7 | verified | [原文](https://www.gov.cn/zhengce/content/202409/content_6977766.htm) |
| 非银行支付机构监督管理条例 | 中华人民共和国国务院令第768号 | 行政法规 | 2024-05-01 | 2026-12-27 | 7 | verified | [原文](https://www.gov.cn/zhengce/zhengceku/202312/content_6920725.htm) |
| 商业银行资本管理办法 | 国家金融监督管理总局令2023年第4号 | 部门规章 | 2024-01-01 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/2024/issue_11126/202401/content_6928796.html) |
| 商业银行大额风险暴露管理办法 | 中国银行保险监督管理委员会令2018年第1号 | 部门规章 | 2018-07-01 | 2026-12-27 | 7 | verified | [原文](https://www.gov.cn/gongbao/content/2018/content_5306826.htm) |
| 商业银行流动性风险管理办法 | 中国银行保险监督管理委员会令2018年第3号 | 部门规章 | 2018-07-01 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/content/2018/content_5312246.htm) |
| 银行保险机构操作风险管理办法 | 国家金融监督管理总局令2023年第5号 | 部门规章 | 2024-07-01 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/2024/issue_11226/202403/content_6940045.html) |
| 银行保险机构关联交易管理办法 | 中国银行保险监督管理委员会令2022年第1号 | 部门规章 | 2022-03-01 | 2026-12-27 | 7 | verified | [原文](https://www.gov.cn/gongbao/2025/issue_12146/202507/content_7030979.html) |
| 商业银行理财业务监督管理办法 | 中国银行保险监督管理委员会令2018年第6号 | 部门规章 | 2018-09-26 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/content/2018/content_5350052.htm) |
| 人民币银行结算账户管理办法 | 中国人民银行令〔2003〕第 5 号 | 部门规章 | 2003-09-01 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/content/2003/content_62368.htm) |
| 金融机构反洗钱和反恐怖融资监督管理办法 | 中国人民银行令〔2021〕第 3 号 | 部门规章 | 2021-08-01 | 2026-12-27 | 5 | verified | [原文](https://www.gov.cn/gongbao/content/2021/content_5616160.htm) |
| 征信业务管理办法 | 中国人民银行令〔2021〕第 4 号 | 部门规章 | 2022-01-01 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/content/2021/content_5654782.htm) |
| 中国人民银行金融消费者权益保护实施办法 | 中国人民银行令〔2020〕第 5 号 | 部门规章 | 2020-11-01 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/content/2020/content_5567753.htm) |
| 银行间债券市场债券登记托管结算管理办法 | 中国人民银行令〔2009〕第 1 号 | 部门规章 | 2009-05-04 | 2026-12-27 | 6 | verified | [原文](https://www.gov.cn/gongbao/content/2009/content_1456084.htm) |

「待核」= 试过但没能在官方页面逐字核实，字段留空。这类条目在判定里只会产出 `UNKNOWN`，不会产出 `NOT_FOUND`——库里没有 ≠ 世上没有。
<!-- coverage:end -->

## 已知限制

- 只做中文，只做这 22 部（其中 2 部待核），条款级摘录不是全文库。
- 「逐字一致」是字面比较：换行、空格、全半角、少数标点会被规整，**文字本身一个字都不能改**。含省略号（`……`）的引文判 `verbatim: null`，因为无法字面比较，不硬判。
- 文号只在写法层面归一（`〔2003〕第5号` = `(2003)5号`），不做机构简称展开：写「银保监会令2018年第3号」而官方全称是「中国银行保险监督管理委员会令2018年第3号」时，结果是 `NOT_FOUND`。这是刻意的——猜简称就会猜错。
- `effective_to` 为空只表示「截至抓取日没查到废止」，不等价于法律上一定有效。

完整已知问题、未实跑项与契约留白处的取舍见 [BLOCKERS.md](BLOCKERS.md)；契约变更记录见 [CHANGELOG.md](CHANGELOG.md)。

## roadmap（最多三条，多了就是许愿）

1. 法规从 22 部扩到 60 部，优先补近三年有修订的高频文件。
2. 加 changelog 自动检查：CI 每周扫官方站点，发现新文件或修订自动开 issue——一个每周自动干活的机器人比任何宣传文案都能证明数据是活的。
3. 把 `fincite mcp` 接进 MCP 目录，让 LLM 客户端能直接调「校验这段引用」。

## 贡献规则

**只接受带官方文号与官方链接的提交，无链接一律关闭。** 细则见 [CONTRIBUTING.md](CONTRIBUTING.md)，数据字段见 [docs/SCHEMA.md](docs/SCHEMA.md)。

仓库内同时跑一个黑名单测试（`tests/test_no_internal_terms.py`）：扫描全文里的组织内部痕迹（机构名、内部系统名、内网域名、内网 IP 等）。<!-- allow:internal-term-mention -->词表公开在 `blacklist/terms.txt`，可被任何人审计。技术上这是防手滑，对外这是一条可被验证的承诺：**这个仓库里不会有任何非公开材料**。

## 免责声明

个人项目，不代表任何机构，不构成法律意见。法规条文著作权归发布机关，本仓库只做结构化摘录并链接指回官方页面。发现问题请提 issue，不要直接改判定逻辑。

代码 Apache-2.0（见 [LICENSE](LICENSE)），`data/` 数据 CC BY 4.0（见 [LICENSE-DATA.md](LICENSE-DATA.md)）。

## 与评测 harness 的关系

`harness/` 仓库的 40 题题库用 `<reg_id>#<clause_id>` 指向本库条目，判分器调用 `fincite verify --json` 校验模型答案里的每条引文。两个仓库共用一份法规数据，不重复劳动：题库负责「问得对」，本库负责「引用是真的」。
