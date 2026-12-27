"""链接存活检查：stdlib urllib，HEAD 失败退 GET，不带请求体。"""
from __future__ import annotations

import urllib.error
import urllib.request
from typing import Dict, List, Optional

from .loader import load_registry

USER_AGENT = "fincite/0.1.0"


def check_url(url: str, timeout: int = 15) -> Dict:
    """HEAD 优先；HEAD 不被接受或失败时退 GET。"""
    last_error = ""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(
            url, method=method, headers={"User-Agent": USER_AGENT}
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return {"url": url, "ok": True, "status": resp.status, "detail": ""}
        except urllib.error.HTTPError as exc:
            last_error = "HTTP %s" % exc.code
            if method == "HEAD":
                continue
            return {"url": url, "ok": False, "status": exc.code, "detail": last_error}
        except Exception as exc:  # 网络不可达 / 超时 / DNS 等
            last_error = "%s: %s" % (type(exc).__name__, exc)
            if method == "HEAD":
                continue
            return {"url": url, "ok": False, "status": None, "detail": last_error}
    return {"url": url, "ok": False, "status": None, "detail": last_error}


def collect_urls(data_dir: Optional[str] = None) -> List[str]:
    registry = load_registry(data_dir)
    urls: List[str] = []
    for reg in registry.regulations:
        if reg.source_url:
            urls.append(reg.source_url)
        for clause in reg.clauses:
            if clause.source_url:
                urls.append(clause.source_url)
    # 去重保序
    seen = set()
    unique: List[str] = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def linkcheck(data_dir: Optional[str] = None, timeout: int = 15) -> List[Dict]:
    return [check_url(u, timeout=timeout) for u in collect_urls(data_dir)]
