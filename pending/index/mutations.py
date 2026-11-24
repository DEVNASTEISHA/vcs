"""
ABSTRACTION

IndexMutation (Protocol):
    apply(idx: Index) -> str | None      # None = no-op; str = --verbose line

SetEntry(entry: IndexEntry)              : IndexMutation    # upsert full entry
RemoveEntry(path: str)                   : IndexMutation    # drop path
UpdateStat(path: str, stat: FsStat)      : IndexMutation    # --refresh
SetExecBit(path: str, on: bool)          : IndexMutation    # --chmod


DESCRIPTION

`IndexMutation` is one atomic change to the in-memory `Index`, expressed as a
+ value object whose only job is to be applied.

- `apply(idx): mutatese `idx` in place; returns `None` on a no-op, or a short
  `--verbose` line when the index actually changed.

The protocol gives sources a way to say *what to change* without touch `Index.add` /
+ /Index.remove themselves. And gives `update-index` a way to apply a stream of
+ changes without caring where they came from.

Four implementations enable `update-index` in doing so:
- `SetEntry(entry)`: Upser (update & insert) a full `IndexEntry` by path. Verbose mode
  prints `add '...'` or `update '...'`.
- `RemoveEntry(path)`: drop a path if presesnt. Verbose mode prints `remove '...'`.
- `UpdateStat(path, stat)`: replace the `stat` on an existing entry, leaaving `oid` &
  `mode` along. Used for `update-index --refresh`.
- `SetExecBit(path, on)`: flip `0o100644` to/from `0o100755` on a regular file.

without this protocol (and four mutations), every source would have to call `Index`
+ directly and every `--verbose` message would be re-derived in three places.
"""

# index/mutations.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from index.index import Index
from index.index_entry import IndexEntry
from worktree.fs_stat import FsStat


class IndexMutation(Protocol):
    def apply(self, idx: Index) -> str | None: ...


# ---- SetEntry --------------------------------------------------------------

@dataclass(frozen=True)
class SetEntry:
    entry: IndexEntry

    def apply(self, idx: Index) -> str | None:
        verb = "update" if idx.contains(self.entry.path) else "add"
        idx.add(self.entry)
        return f"{verb} '{self.entry.path}'"


# ---- RemoveEntry -----------------------------------------------------------

@dataclass(frozen=True)
class RemoveEntry:
    path: str

    def apply(self, idx: Index) -> str | None:
        if idx.remove(self.path):
            return f"remove '{self.path}'"
        return None


# ---- UpdateStat ------------------------------------------------------------

@dataclass(frozen=True)
class UpdateStat:
    path: str
    stat: FsStat

    def apply(self, idx: Index) -> str | None:
        existing = idx.get(self.path)
        if existing is None or existing.stat == self.stat:
            return None
        idx.add(IndexEntry(
            path=existing.path,
            oid=existing.oid,
            mode=existing.mode,
            stat=self.stat,
        ))
        return f"refresh '{self.path}'"


# ---- SetExecBit ------------------------------------------------------------

_EXEC_BIT = 0o111
_REGULAR_FILE_MODES = frozenset({0o100644, 0o100755})


@dataclass(frozen=True)
class SetExecBit:
    path: str
    on: bool

    def apply(self, idx: Index) -> str | None:
        existing = idx.get(self.path)
        if existing is None or existing.mode not in _REGULAR_FILE_MODES:
            return None
        new_mode = (
            0o100755 if self.on else 0o100644
        )
        if existing.mode == new_mode:
            return None
        idx.add(IndexEntry(
            path=existing.path,
            oid=existing.oid,
            mode=new_mode,
            stat=existing.stat,
        ))
        return f"chmod {'+x' if self.on else '-x'} '{self.path}'"


