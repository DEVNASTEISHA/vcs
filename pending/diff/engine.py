"""
ABSTRACTION

ZERO_OID = "0" * 40

SnapshotEntry (frozen):
    path        : str
    mode        : int
    oid         : str   # actual content oid (40-hex), used for equality checks
    display_oid : str   # oid rendered in --raw (ZERO_OID for unstaged worktree)

DiffRecord (frozen):
    path      : str
    status    : Literal["A", "M", "D"]
    old_entry : SnapshotEntry | None
    new_entry : SnapshotEntry | None

ContentSource (Protocol):
    read_bytes(entry: SnapshotEntry) -> bytes

diff_snapshots(left, right, pathspecs=()) -> list[DiffRecord]

DESCRIPTION

Pure path-indexed comparison engine shared across `diff-files`,
`diff-index`, and `diff-tree`. Operates exclusively on in-memory
`SnapshotEntry` maps: no I/O, no CLI parsing, no output formatting.
"""

# diff/engine.py
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import fnmatch
from typing import Literal, Protocol


ZERO_OID = "0" * 40
DiffStatus = Literal["A", "M", "D"]


@dataclass(frozen=True)
class SnapshotEntry:
    path: str
    mode: int
    oid: str
    display_oid: str


@dataclass(frozen=True)
class DiffRecord:
    path: str
    status: DiffStatus
    old_entry: SnapshotEntry | None
    new_entry: SnapshotEntry | None


class ContentSource(Protocol):
    def read_bytes(self, entry: SnapshotEntry) -> bytes: ...


def matches_pathspecs(path: str, pathspecs: Iterable[str]) -> bool:
    specs = tuple(pathspecs)
    if not specs:
        return True
    return any(_match_one(path, spec) for spec in specs)


def _match_one(path: str, spec: str) -> bool:
    if spec == "":
        return True
    if any(ch in spec for ch in ("*", "?", "[")):
        return fnmatch.fnmatchcase(path, spec)
    return path == spec or path.startswith(spec + "/")


def diff_snapshots(
    left: Mapping[str, SnapshotEntry],
    right: Mapping[str, SnapshotEntry],
    pathspecs: Iterable[str] = (),
) -> list[DiffRecord]:
    specs = tuple(pathspecs)
    all_paths = sorted(set(left.keys()) | set(right.keys()))
    records: list[DiffRecord] = []

    for path in all_paths:
        if specs and not matches_pathspecs(path, specs):
            continue

        old = left.get(path)
        new = right.get(path)

        if old is None and new is not None:
            records.append(DiffRecord(path=path, status="A", old_entry=None, new_entry=new))
        elif old is not None and new is None:
            records.append(DiffRecord(path=path, status="D", old_entry=old, new_entry=None))
        elif old is not None and new is not None:
            if old.mode != new.mode or old.oid != new.oid:
                records.append(DiffRecord(path=path, status="M", old_entry=old, new_entry=new))

    return records
