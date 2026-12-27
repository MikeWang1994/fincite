"""stdio JSON-RPC 2.0 MCP 服务：initialize / tools/list / tools/call。

stdout 只输出协议 JSON，不打印日志；日志一律走 stderr。
"""
from __future__ import annotations

import json
import sys
from typing import Dict, Optional

from .check import check_text, verify_citation

TOOLS = [
    {
        "name": "check_citations",
        "description": "从一段自由文本中抽取全部法规引用并逐条判定（存在性/时效性/逐字一致性）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "待检查的自由文本"},
                "as_of": {"type": "string", "description": "基准日 YYYY-MM-DD，缺省为今天"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "verify_citation",
        "description": "判定单条法规引用；doc_number 与 title 至少给一个。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "doc_number": {"type": "string"},
                "title": {"type": "string"},
                "clause": {"type": "string"},
                "quote": {"type": "string"},
                "as_of": {"type": "string"},
            },
        },
    },
]


def _result(payload: Dict) -> Dict:
    return {"jsonrpc": "2.0", "result": payload}


def _error(code: int, message: str) -> Dict:
    return {"jsonrpc": "2.0", "error": {"code": code, "message": message}}


def _handle(request: Dict) -> Optional[Dict]:
    method = request.get("method")
    params = request.get("params") or {}
    req_id = request.get("id")

    if method == "initialize":
        return _result({
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fincite", "version": "0.1.0"},
        })

    if method == "tools/list":
        return _result({"tools": TOOLS})

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "check_citations":
            payload = check_text(
                text=args.get("text", ""),
                as_of=args.get("as_of"),
            )
            return _result({"content": [{"type": "json", "json": payload}]})
        if name == "verify_citation":
            payload = verify_citation(
                doc_number=args.get("doc_number"),
                title=args.get("title"),
                clause=args.get("clause"),
                quote=args.get("quote"),
                as_of=args.get("as_of"),
            )
            return _result({"content": [{"type": "json", "json": payload}]})
        return _error(-32601, "unknown tool: %s" % name)

    return _error(-32601, "unknown method: %s" % method)


def serve(stdin=sys.stdin, stdout=sys.stdout) -> int:
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            response = _error(-32700, "parse error")
        else:
            response = _handle(request)
        if response is not None and "id" in request:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0
