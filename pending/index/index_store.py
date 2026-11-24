"""
ABSTRACT:

IndexStore (Protocol):
    read()  -> bytes          # raises IndexNotFoundError if absent
    write(raw: bytes) -> None # atomic replace
    exists() -> bool

DiskIndexStore(vcs_dir: Path) : IndexStore

---
DESCRIPTION:

A three-method protocol:
- `read() -> bytes` returns the entire file as `bytes`.
- `exists() -> bool` true if the path exists
- `write() -> None` performs an `atomic_write` over the path
  + and the given data.

No dependencies.
"""

# index/index_store.py
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from errors.errors import IndexNotFoundError
from vcs.atomic_write import atomic_write


class IndexStore(Protocol):
    def read(self) -> bytes: ...
    def write(self, raw: bytes) -> None: ...
    def exists(self) -> bool: ...


class DiskIndexStore:
    def __init__(self, vcs_dir: Path) -> None:
        self._path = Path(vcs_dir) / "index"

    def exists(self) -> bool:
        return self._path.is_file()

    def read(self) -> bytes:
        try:
            return self._path.read_bytes()
        except FileNotFoundError:
            raise IndexNotFoundError(self._path) from None

    def write(self, raw: bytes) -> None:
        atomic_write(self._path, raw)


