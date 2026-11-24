"""
WorkTreeReader (Protocol):
    read(path: str) -> bytes              # raises FileNotFoundError
    stat(path: str) -> FsStat             # raises FileNotFoundError
    exists(path: str) -> bool

LocalWorkTreeReader(root: Path) : WorkTreeReader

Sources need to
- read file bytes to hand to BlobWriter,
- capture `FsStat` to store in `IndexEntry`.

Without this seam, sources would call `Path(path).read_bytes()`
+ and `os.stat(path)` directly.

All paths are worktree-relative POSIX strings (e.g. `"src/file.ext"`).
What is important is that, the protocol NEVER exposes absolute paths or
+ `Path` objects.
"""

# worktree/reader.py
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from worktree.fs_stat import FsStat


class WorkTreeReader(Protocol):
    def read(self, path: str) -> bytes: ...
    def stat(self, path: str) -> FsStat: ...
    def exists(self, path: str) -> bool: ...


class LocalWorkTreeReader:
    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def read(self, path: str) -> bytes:
        return self._path(path).read_bytes()

    def stat(self, path: str) -> FsStat:
        st = self._path(path).stat()
        return FsStat(
            ctime_s=st.st_ctime_ns // 1_000_000_000,
            ctime_ns=st.st_ctime_ns % 1_000_000_000,
            mtime_s=st.st_mtime_ns // 1_000_000_000,
            mtime_ns=st.st_mtime_ns % 1_000_000_000,
            dev=st.st_dev,
            ino=st.st_ino,
            uid=st.st_uid,
            gid=st.st_gid,
            size=st.st_size,
            mode=st.st_mode,
        )

    def exists(self, path: str) -> bool:
        return self._path(path).is_file()

    def _path(self, path: str) -> Path:
        return self._root / path


