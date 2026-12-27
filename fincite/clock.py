"""基准日时钟：as_of 判定，生效区间两端含。"""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional


def parse_date(s: str) -> Optional[date]:
    """解析 YYYY-MM-DD；空串返回 None；非法日期抛 ValueError。"""
    if s is None or s == "":
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("illegal date: %r" % s)


class Clock:
    """以固定基准日做时效性判定。"""

    def __init__(self, as_of):
        if isinstance(as_of, date):
            self.as_of = as_of
        else:
            self.as_of = parse_date(as_of)
        if self.as_of is None:
            raise ValueError("as_of must be a YYYY-MM-DD date")

    def in_force(self, effective_from: str, effective_to: str):
        """返回 True / False / None（两端日期均缺失时无法判定）。"""
        f = parse_date(effective_from)
        t = parse_date(effective_to)
        if f is None and t is None:
            return None
        if f is not None and self.as_of < f:
            return False
        if t is not None and self.as_of > t:
            return False
        return True
