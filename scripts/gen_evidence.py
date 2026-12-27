# -*- coding: utf-8 -*-
"""Generate evidence markdown files for batch A regulations from YAML."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "data" / "regulations"
EVI = ROOT / "data" / "evidence"
EVI.mkdir(parents=True, exist_ok=True)

PROVENANCE = {
    "npc-pbc-law": "doc_number: 公报令文首段「中华人民共和国主席令 第　十二　号」逐字命中；effective_from: 修改决定末段「本决定自2004年2月1日起施行」逐字命中。",
    "npc-negotiable-instruments": "doc_number: 令页标题「中华人民共和国主席令（十届第22号）」逐字命中；effective_from: 附则第一百一十条「本法自１９９６年１月１日起施行」逐字命中。",
    "npc-securities": "doc_number: 主席令第三十七号逐字命中；effective_from: 附则第二百二十六条「本法自2020年3月1日起施行」逐字命中。",
    "npc-aml": "doc_number: 主席令第三十八号逐字命中；effective_from: 附则第六十五条「本法自2025年1月1日起施行」逐字命中。",
    "npc-personal-info": "doc_number: 主席令第九十一号逐字命中；effective_from: 附则第七十四条「本法自2021年11月1日起施行」逐字命中。",
    "npc-data-security": "doc_number: 主席令第八十四号逐字命中；effective_from: 附则第五十五条「本法自2021年9月1日起施行」逐字命中。",
    "statecouncil-nonbank-payment": "doc_number: 页面发文字号「国令第768号」、令文「中华人民共和国国务院令 第768号」逐字命中；effective_from: 令文「自2024年5月1日起施行」逐字命中。",
    "statecouncil-network-data": "doc_number: 页面发文字号「国令第790号」、令文「中华人民共和国国务院令 第790号」逐字命中；effective_from: 令文「自2025年1月1日起施行」逐字命中。",
    "statecouncil-deposit-insurance": "doc_number: 令文「中华人民共和国国务院令 第　660　号」逐字命中；effective_from: 令文「自2015年5月1日起施行」逐字命中。",
}

PENDING_NOTE = {
    "npc-commercial-bank": "未在允许域名（npc.gov.cn、gov.cn、pbc.gov.cn、nfra.gov.cn、csrc.gov.cn）取得可逐字核对的现行修正版全文 HTML。nfra.gov.cn 页面为前端渲染，可下载的 PDF 文本层将全角逗号提取为半角，与公布原文不一致；按宁缺勿假置 pending。",
    "npc-cyber-security": "未在允许域名取得2025年修正后可逐字核对的全文 HTML。全国人大公报 PDF 文本层将全角逗号提取为半角，与公布原文不一致；gov.cn 仅公布修改决定。按宁缺勿假置 pending。",
}

EXPECTED = list(PROVENANCE) + list(PENDING_NOTE)
for rid in EXPECTED:
    y = REG / f"{rid}.yaml"
    if not y.exists():
        print("skip", rid)
        continue
    data = yaml.safe_load(y.read_text(encoding="utf-8"))
    lines = [f"# {rid}", ""]
    if data["status"] == "verified":
        lines += [
            f"- source_url: {data['source_url']}",
            f"- retrieved_at: {data['retrieved_at']}",
            f"- downloaded_file: data/evidence/raw/{rid}.txt",
            f"- page_title: {data['title']}",
            "",
            "## 关键字段出处",
            f"- {PROVENANCE[rid]}",
            "",
            "## 已录入条款原文片段",
            "",
        ]
        for c in data["clauses"]:
            for i, para in enumerate(c["text"].split("\n")):
                prefix = c["clause_id"] if i == 0 else ""
                lines.append(f"> {prefix} {para}".rstrip())
            lines.append("")
    else:
        lines += [
            "- source_url: \"\"",
            "- retrieved_at: \"\"",
            f"- downloaded_file: data/evidence/raw/{rid}.txt",
            f"- page_title: {data['title']}",
            "",
            "## 阻塞说明",
            PENDING_NOTE[rid],
            "",
        ]
    (EVI / f"{rid}.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote", rid)
