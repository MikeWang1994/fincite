"""fincite 命令行入口。

退出码：
- 0 正常；1 触发 --fail-on / 校验存在问题 / 坏链；2 参数非法或数据目录损坏；
- 3 verify 判定为非 VERIFIED（调用方分流用，不是异常）。
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from . import __version__
from .check import check_text, verify_citation
from .linkcheck import linkcheck
from .loader import load_registry
from .validate import validate

RANK = {"VERIFIED": 0, "STALE": 1, "NOT_FOUND": 2, "UNKNOWN": 3}


def _reconfigure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _read_input(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8", errors="replace")


# ---------- check ----------

def _cmd_check(args: argparse.Namespace) -> int:
    try:
        text = _read_input(args.file)
    except OSError as exc:
        print("无法读取输入: %s" % exc, file=sys.stderr)
        return 2

    source = "<stdin>" if args.file == "-" else args.file
    result = check_text(text, as_of=args.as_of, data_dir=args.data_dir)
    result["input"]["source"] = source

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.format == "csv":
        _print_csv(result["items"])
    elif args.format == "markdown":
        _print_markdown(result["items"], result["summary"].get("bare_clauses", 0))
    else:
        _print_table(result["items"], result["summary"].get("bare_clauses", 0))

    if args.out:
        Path(args.out).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    return _fail_on(result["items"], args.fail_on)


def _fail_on(items: List[Dict], level: str) -> int:
    if level == "none" or not items:
        return 0
    threshold = {"stale": "STALE", "not-found": "NOT_FOUND", "unverified": "VERIFIED"}[level]
    for it in items:
        if RANK[it["status"]] >= RANK[threshold]:
            return 1
    return 0


def _print_table(items: List[Dict], bare: int) -> None:
    header = ["#", "引文", "状态", "ok", "理由"]
    rows = [header]
    for it in items:
        rows.append([
            str(it["index"]),
            it["quote"],
            it["status"],
            "yes" if it["ok"] else "no",
            ",".join(it["reasons"]) or "-",
        ])
    width = [max(len(r[i]) for r in rows) for i in range(len(header))]
    for row in rows:
        print("  ".join(c.ljust(width[i]) for i, c in enumerate(row)))
    if bare:
        print("注：检出 %d 处裸条款引用未判定。" % bare)


def _print_markdown(items: List[Dict], bare: int) -> None:
    print("| # | 引文 | 状态 | ok | 理由 |")
    print("|---|---|---|---|---|")
    for it in items:
        print("| %d | %s | %s | %s | %s |" % (
            it["index"], it["quote"], it["status"],
            "yes" if it["ok"] else "no", ",".join(it["reasons"]) or "-",
        ))
    if bare:
        print("\n注：检出 %d 处裸条款引用未判定。" % bare)


def _print_csv(items: List[Dict]) -> None:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["index", "quote", "status", "ok", "reasons", "reg_id", "clause_id"])
    for it in items:
        writer.writerow([
            it["index"], it["quote"], it["status"],
            "yes" if it["ok"] else "no",
            ";".join(it["reasons"]), it["reg_id"] or "", it["clause_id"] or "",
        ])
    print(buf.getvalue().rstrip("\n"))


# ---------- verify ----------

def _cmd_verify(args: argparse.Namespace) -> int:
    if not args.doc_number and not args.title:
        print("--doc-number 与 --title 至少给一个", file=sys.stderr)
        return 2
    item = verify_citation(
        doc_number=args.doc_number, title=args.title, clause=args.clause,
        quote=args.quote, as_of=args.as_of, data_dir=args.data_dir,
    )
    print(json.dumps(item, ensure_ascii=False, indent=2))
    return 0 if item["status"] == "VERIFIED" and item["ok"] else 3


# ---------- validate ----------

def _cmd_validate(args: argparse.Namespace) -> int:
    report = validate(data_dir=args.data_dir, deep=args.deep)
    for issue in report["issues"]:
        print("[%s] %s: %s" % (issue["level"], issue["reg_id"], issue["message"]))
    print("----")
    print("条目 %d；错误 %d；警告 %d" % (
        report["regulations"], report["error_count"], report["warning_count"]))

    failed = report["error_count"] > 0
    if args.strict:
        failed = failed or report["warning_count"] > 0
    return 1 if failed else 0


# ---------- linkcheck ----------

def _cmd_linkcheck(args: argparse.Namespace) -> int:
    results = linkcheck(data_dir=args.data_dir, timeout=args.timeout)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print("%s  %s  %s" % ("OK" if r["ok"] else "BAD", r["status"], r["url"]))
    return 0 if all(r["ok"] for r in results) else 1


# ---------- list ----------

def _cmd_list(args: argparse.Namespace) -> int:
    registry = load_registry(args.data_dir)
    rows = registry.regulations
    if args.status:
        rows = [r for r in rows if r.status == args.status]
    if args.format == "json":
        print(json.dumps([
            {
                "reg_id": r.reg_id, "title": r.title, "doc_number": r.doc_number,
                "level": r.level, "effective_from": r.effective_from,
                "effective_to": r.effective_to, "status": r.status,
            }
            for r in rows
        ], ensure_ascii=False, indent=2))
    else:
        for r in rows:
            print("%-28s %-10s %s" % (r.reg_id, r.status, r.title))
    return 0


# ---------- index ----------

def _cmd_index(args: argparse.Namespace) -> int:
    registry = load_registry(args.data_dir)
    verified = sum(1 for r in registry.regulations if r.status == "verified")
    pending = sum(1 for r in registry.regulations if r.status == "pending")
    payload = {
        "generated_at": date.today().isoformat(),
        "count": registry.loaded_count,
        "verified": verified,
        "pending": pending,
        "regulations": [
            {
                "reg_id": r.reg_id,
                "title": r.title,
                "doc_number": r.doc_number,
                "level": r.level,
                "effective_from": r.effective_from,
                "effective_to": r.effective_to,
                "status": r.status,
                "path": "data/regulations/%s.yaml" % r.reg_id,
            }
            for r in registry.regulations
        ],
    }
    if args.build:
        index_path = registry.source_dir / "INDEX.yaml"
        index_path.write_text(
            yaml.safe_dump(payload, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        print("已写入 %s" % index_path)
    else:
        print(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False))
    return 0


# ---------- mcp ----------

def _cmd_mcp(_args: argparse.Namespace) -> int:
    from .mcp import serve
    return serve()


# ---------- parser ----------

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--data-dir", help="数据目录（默认包内 data/，可用 FINCITE_DATA_DIR 覆盖）")

    parser = argparse.ArgumentParser(prog="fincite", description="法规引用逐字核验工具", parents=[common])
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="检查自由文本中的全部引用", parents=[common])
    p_check.add_argument("file", help="文本文件路径，- 表示 stdin")
    p_check.add_argument("--as-of", help="基准日 YYYY-MM-DD")
    p_check.add_argument("--format", choices=["table", "json", "markdown", "csv"], default="table")
    p_check.add_argument("--out", help="把 JSON 结果写入指定路径")
    p_check.add_argument("--fail-on", choices=["none", "stale", "not-found", "unverified"], default="none")
    p_check.set_defaults(func=_cmd_check)

    p_verify = sub.add_parser("verify", help="判定单条引用", parents=[common])
    p_verify.add_argument("--doc-number")
    p_verify.add_argument("--title")
    p_verify.add_argument("--clause")
    p_verify.add_argument("--quote")
    p_verify.add_argument("--as-of")
    p_verify.add_argument("--json", action="store_true", help="（保留兼容，verify 始终输出 JSON）")
    p_verify.set_defaults(func=_cmd_verify)

    p_validate = sub.add_parser("validate", help="schema 与一致性校验", parents=[common])
    p_validate.add_argument("--strict", action="store_true", help="pending 条目也算失败")
    p_validate.add_argument("--deep", action="store_true", help="深检条文是否在留痕材料中逐字命中")
    p_validate.set_defaults(func=_cmd_validate)

    p_link = sub.add_parser("linkcheck", help="检查 source_url 存活", parents=[common])
    p_link.add_argument("--timeout", type=int, default=15)
    p_link.add_argument("--json", action="store_true")
    p_link.set_defaults(func=_cmd_linkcheck)

    p_list = sub.add_parser("list", help="列出库内条目", parents=[common])
    p_list.add_argument("--status", choices=["verified", "pending"])
    p_list.add_argument("--format", choices=["table", "json"], default="table")
    p_list.set_defaults(func=_cmd_list)

    p_index = sub.add_parser("index", help="生成/查看 INDEX.yaml", parents=[common])
    p_index.add_argument("--build", action="store_true", help="写入 data/INDEX.yaml")
    p_index.set_defaults(func=_cmd_index)

    p_mcp = sub.add_parser("mcp", help="stdio JSON-RPC 服务", parents=[common])
    p_mcp.set_defaults(func=_cmd_mcp)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    _reconfigure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError, yaml.YAMLError) as exc:
        print("数据或参数错误: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
