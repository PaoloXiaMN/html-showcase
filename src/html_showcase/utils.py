"""Shared lightweight utilities for html_showcase."""

import datetime
import html
import re
from pathlib import Path
from typing import Any, Optional


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


_DATE_IN_NAME = re.compile(r"(?<!\d)(?:\d{4}-\d{2}-\d{2}|\d{8})(?!\d)")


def production_dated_path(path: str, date_str: Optional[str] = None) -> str:
    """按交付物命名规则给输出文件名补「制作日期」前缀。

    规则：<YYYY-MM-DD> <原文件名>；日期取制作当天（本机本地时间），不是分享/活动日期。
    文件名已含 YYYY-MM-DD 或 YYYYMMDD 时原样返回，避免重复加日期。
    """
    p = Path(path).expanduser()
    if _DATE_IN_NAME.search(p.name):
        return str(path)
    stamp = date_str or datetime.date.today().isoformat()
    return str(p.with_name(f"{stamp} {p.name}"))
