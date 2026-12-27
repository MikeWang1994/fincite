"""发布前把仓库根目录的 data/ 复制进包内，让从 PyPI 装出来的 wheel 开箱就有数据。

为什么需要这一步：源码检出时 `fincite` 默认读仓库根 `data/`；而 pip 装出来的包里没有
仓库根，只有 `site-packages/fincite/`。不复制的话，用户装完第一次运行会看到全部
UNKNOWN/no_data_loaded——技术上诚实，体验上等于没装好。

在打包前跑一次：
    python tools/prepare_package_data.py
    python -m build
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "data"
DST = REPO / "fincite" / "data"


def main() -> int:
    ap = argparse.ArgumentParser(description="sync data/ into the package before building a wheel")
    ap.add_argument("--check", action="store_true", help="只比对不写入；不一致时退出码 1")
    args = ap.parse_args()

    if not (SRC / "regulations").is_dir():
        print("没有找到 data/regulations/，先在仓库根补数据。")
        return 1

    src_files = {p.relative_to(SRC).as_posix(): p for p in SRC.rglob("*") if p.is_file()
                 and p.suffix in {".yaml", ".md", ".txt"}}
    dst_files = {p.relative_to(DST).as_posix(): p for p in DST.rglob("*") if p.is_file()
                 and p.suffix in {".yaml", ".md", ".txt"}} if DST.is_dir() else {}

    missing = sorted(set(src_files) - set(dst_files))
    changed = sorted(k for k in (set(src_files) & set(dst_files))
                     if src_files[k].read_bytes() != dst_files[k].read_bytes())
    stale = sorted(set(dst_files) - set(src_files))

    if args.check:
        ok = not (missing or changed or stale)
        print("包内数据%s" % ("与 data/ 一致" if ok else "过期"))
        for label, items in (("缺少", missing), ("内容不一致", changed), ("多余", stale)):
            if items:
                print("  %s %d 个：%s" % (label, len(items), ", ".join(items[:8])))
        return 0 if ok else 1

    if DST.exists():
        shutil.rmtree(DST)
    # 只排掉抓取期的 HTML 原件；evidence/raw/*.txt 要带上，因为 `validate --deep` 的逐字自证
    # 靠的就是这份原文快照，装出来的包也得能自证。
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("*.html"))
    copied = sum(1 for p in DST.rglob("*") if p.is_file())
    print("已把 data/ 复制进包内：%s（%d 个文件）" % (DST, copied))
    print("下一步：python -m build && python -m twine check dist/*")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
