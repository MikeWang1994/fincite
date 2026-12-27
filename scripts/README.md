# scripts/

采集期用过的脚本，留在这里是为了让数据可复跑、可追溯 —— 不是发行版的一部分，`pip install fincite` 不会带上它们。

| 脚本 | 作用 | 备注 |
|---|---|---|
| `fetch_raw.py` | 按 URL 抓官方页面，落到 `data/evidence/raw/<reg_id>.txt` | stdlib `urllib`，UA `fincite/0.1.0` |
| `fetch_pdf.py` | 抓 PDF 并抽文本层 | **有坑**：官方 PDF 的文本层会把全角逗号抽成半角，导致逐字自证失败。两部 `pending` 法规就是卡在这里 |
| `gen_evidence.py` | 由 raw 文本生成 `data/evidence/<reg_id>.md` 留痕 | 记录 URL、抓取时间、条款抽取位置 |
| `validate_batch_a.py` | 2026-12-27 第一批（法律与行政法规 11 部）的自检脚本 | **批A专用**，硬编码了那 11 个 reg_id。通用校验请用 `fincite validate --deep` |

真正的校验入口是 CLI，不是这些脚本：

```bash
fincite validate --data-dir data --deep    # 字段 + 逐字子串
fincite linkcheck --data-dir data          # 链接存活
```

`validate --deep` 的判据比任何脚本都硬：每条条款的 `text` 去掉空白后，必须是 `data/evidence/raw/<reg_id>.txt` 去空白后的连续子串。对不上就报错，不给人放行的口子。批A 期间就是靠这条抓到并修正了一处漏字（非银行支付条例第二十七条「应当根据」）。
