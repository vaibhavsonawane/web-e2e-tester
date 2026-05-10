from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path


def utcnow() -> datetime:
    return datetime.now(UTC)


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
