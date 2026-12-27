"""数据加载：glob data/regulations/*.yaml，建文号 / 标题双向索引。

目录解析顺序：--data-dir > 环境变量 FINCITE_DATA_DIR > 包内 data/ > 源码检出根目录 data/。

为什么要有「包内 data/」这一层：从 PyPI 装出来的 wheel 里没有仓库根目录，
只有 site-packages/fincite/。发布前用 tools/prepare_package_data.py 把 data/ 复制进包内，
装出来的用户才能开箱即用；源码检出场景则直接用仓库根的 data/，不必复制。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

from .normalize import normalize_doc_number, normalize_title
from .schema import Regulation


def resolve_data_dir(cli_dir: Optional[str]) -> Path:
    if cli_dir:
        return Path(cli_dir)
    env = os.environ.get("FINCITE_DATA_DIR")
    if env:
        return Path(env)

    pkg_dir = Path(__file__).resolve().parent
    pkg_data = pkg_dir / "data"
    if (pkg_data / "regulations").is_dir() and any((pkg_data / "regulations").glob("*.yaml")):
        return pkg_data
    repo_data = pkg_dir.parent / "data"
    if (repo_data / "regulations").is_dir():
        return repo_data
    return pkg_data



class Registry:
    """内存索引；空目录时 loaded_count 为 0，引擎降级为 UNKNOWN/no_data_loaded。"""

    def __init__(self, source_dir: Path, regulations: List[Regulation]):
        self.source_dir = Path(source_dir)
        self.regulations: List[Regulation] = regulations
        self.by_reg_id: Dict[str, Regulation] = {}
        self.by_doc_number: Dict[str, Regulation] = {}
        self.by_title: Dict[str, Regulation] = {}

        for reg in regulations:
            self.by_reg_id[reg.reg_id] = reg
            if reg.doc_number:
                self.by_doc_number[normalize_doc_number(reg.doc_number)] = reg
            if reg.title:
                self.by_title[normalize_title(reg.title)] = reg
            for alias in reg.title_aliases:
                self.by_title[normalize_title(alias)] = reg

    @property
    def loaded_count(self) -> int:
        return len(self.regulations)

    def resolve(self, doc_number: Optional[str], title: Optional[str]
                ) -> Tuple[Optional[Regulation], Optional[str]]:
        """按标题（含别名）或文号命中；返回 (reg, matched_by)。"""
        if title:
            reg = self.by_title.get(normalize_title(title))
            if reg is not None:
                return reg, "title"
        if doc_number:
            reg = self.by_doc_number.get(normalize_doc_number(doc_number))
            if reg is not None:
                return reg, "doc_number"
        return None, None


def _load_one(path: Path) -> Regulation:
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError("data file is not a mapping: %s" % path)
    return Regulation.from_dict(data)


def load_registry(data_dir: Optional[str] = None) -> Registry:
    root = resolve_data_dir(data_dir)
    reg_dir = root / "regulations"
    regulations: List[Regulation] = []
    if reg_dir.is_dir():
        for path in sorted(reg_dir.glob("*.yaml")):
            regulations.append(_load_one(path))
    return Registry(root, regulations)
