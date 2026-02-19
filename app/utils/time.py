from __future__ import annotations

from datetime import datetime, timedelta, timezone


def parse_since(since: str | None) -> datetime | None:
    if not since:
        return None
    if since.endswith("d"):
        return datetime.now(timezone.utc) - timedelta(days=int(since[:-1]))
    raise ValueError("Only day shorthand is supported, e.g., 7d")
