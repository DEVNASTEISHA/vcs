"""
ABSTRACTION

MutationSource (Protocol):
    mutations(idx: Index) -> Iterable[IndexMutation]

FileArgsSource(paths, add, remove, force_remove, chmod_on, reader, blobs)
StdinPathsSource(lines, ...same modifiers..., reader, blobs)   # delegates to FileArgsSource
IndexInfoSource(lines)                                         # parser → mutations
RefreshSource(paths | None, reader)                            # stat-only

DESCRIPTION

`MutationSource` is the thing that decides which mutations a command produces;
`sources` holds the three concrete sourcesc `update-index` needs:

- `FileArgsSource`
    - the argv/`--stdin` path.
- `IndexInfoSOurce`
    - the `--index-info` path.
- `RefreshSource`
    - the `--refresh` path.
"""

# index/sources.py
from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from index.index import Index
from index.index_entry import IndexEntry
from index.index_info_parser import DeleteEvent, UpsertEvent, parse_line
from index.mutations import (
    IndexMutation,
    RemoveEntry,
    SetEntry,
    SetExecBit,
    UpdateStat,
)
from object.blob_writer import BlobWriter
from worktree.fs_stat import FsStat
from worktree.reader import WorkTreeReader


class MutationSource(Protocol):
    def mutations(self, idx: Index) -> Iterable[IndexMutation]: ...


_REGULAR_MODE = 0o100644
_EXEC_MODE    = 0o100755
_ANY_EXEC     = 0o111

# Shared frozen placeholder for entries built without a worktree stat.
_EMPTY_STAT = FsStat(0, 0, 0, 0, 0, 0, 0, 0, 0, 0)


# ---- FileArgsSource --------------------------------------------------------

class FileArgsSource:
    def __init__(
        self,
        paths: Iterable[str],
        add: bool,
        remove: bool,
        force_remove: bool,
        chmod_on: bool | None,
        reader: WorkTreeReader,
        blobs: BlobWriter,
    ) -> None:
        self._paths        = paths
        self._add          = add
        self._remove       = remove
        self._force_remove = force_remove
        self._chmod_on     = chmod_on
        self._reader       = reader
        self._blobs        = blobs

    def mutations(self, idx: Index) -> Iterable[IndexMutation]:
        for path in self._paths:
            yield from self._for_path(path, idx)

    def _for_path(self, path: str, idx: Index) -> Iterable[IndexMutation]:
        tracked = idx.contains(path)

        if self._force_remove and tracked:
            yield RemoveEntry(path)
            return

        if not self._reader.exists(path):
            if tracked and self._remove:
                yield RemoveEntry(path)
            return

        if not tracked and not self._add:
            return

        data = self._reader.read(path)
        oid  = self._blobs.write_blob(data)
        stat = self._reader.stat(path)
        mode = _EXEC_MODE if stat.mode & _ANY_EXEC else _REGULAR_MODE

        yield SetEntry(IndexEntry(path=path, oid=oid, mode=mode, stat=stat))

        if self._chmod_on is not None:
            yield SetExecBit(path=path, on=self._chmod_on)


# ---- IndexInfoSource -------------------------------------------------------

class IndexInfoSource:
    def __init__(self, lines: Iterable[str]) -> None:
        self._lines = lines

    def mutations(self, idx: Index) -> Iterable[IndexMutation]:
        for raw in self._lines:
            line = raw[:-1] if raw.endswith("\n") else raw
            if not line:
                continue
            event = parse_line(line)
            if isinstance(event, UpsertEvent):
                yield SetEntry(IndexEntry(
                    path=event.path,
                    oid=event.oid,
                    mode=event.mode,
                    stat=_EMPTY_STAT,
                ))
            else:  # DeleteEvent
                yield RemoveEntry(event.path)


# ---- RefreshSource ---------------------------------------------------------

class RefreshSource:
    def __init__(self, paths: list[str] | None, reader: WorkTreeReader) -> None:
        self._paths  = paths
        self._reader = reader

    def mutations(self, idx: Index) -> Iterable[IndexMutation]:
        paths = (
            self._paths if self._paths is not None
            else [e.path for e in idx.entries()]
        )
        for path in paths:
            if not idx.contains(path):
                continue
            try:
                stat = self._reader.stat(path)
            except FileNotFoundError:
                continue
            yield UpdateStat(path=path, stat=stat)


