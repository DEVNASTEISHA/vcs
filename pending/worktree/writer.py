from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol


class WorkTreeWriter(Protocol):
    def write(self, path: str, data: bytes, *, executable: bool) -> None: ...
    def exists(self, path: str) -> bool: ...
    def remove(self, path: str) -> bool: ...


class LocalWorkTreeWriter:
    """Filesystem writer rooted at the worktree root."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def write(self, path: str, data: bytes, *, executable: bool) -> None:
        full = self._root / path
        parent = full.parent
        if not parent.exists():
            parent.mkdir(parents=True, exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)
        os.chmod(full, 0o755 if executable else 0o644)

    def exists(self, path: str) -> bool:
        return os.path.lexists(self._root / path)

    def remove(self, path: str) -> bool:
        try:
            os.unlink(self._root / path)
            return True
        except FileNotFoundError:
            return False

