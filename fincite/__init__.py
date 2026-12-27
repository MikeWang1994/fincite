"""fincite：法规引用逐字核验引擎。"""
from __future__ import annotations

from .check import check_text, verify_citation

__version__ = "0.1.0"

__all__ = ["__version__", "check_text", "verify_citation"]
