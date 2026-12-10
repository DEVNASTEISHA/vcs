"""
ABSTRACTION

ObjectStoreContentSource(store: ObjectStore)   : ContentSource
WorkTreeContentSource(reader: WorkTreeReader)  : ContentSource

snapshot_from_index(idx: Index) -> dict[str, SnapshotEntry]
snapshot_from_worktree(paths: Iterable[str], reader: WorkTreeReader) -> dict[str, SnapshotEntry]
snapshot_from_tree(tree_oid: str, objects: ObjectStore, recursive: bool = True) -> dict[str, SnapshotEntry]

DESCRIPTION

Adapters that materialize path-indexed snapshots and lazy byte readers
from the three VCS spaces (object store trees, index, worktree) so the
shared diff engine stays completely decoupled from storage details (DIP).
"""

# diff/snapshots.py
from __future__ import annotations

from collections.abc import Iterable

from diff.engine import SnapshotEntry, ZERO_OID
from errors.errors import ObjectCorruptError
from index.index import Index
from index.tree_flattener import TreeFlattener
from object.object_codec import encode_object, produce_oid
from object.object_store import ObjectStore
from object.objects import read_object
from object.tree_codec import decode_tree
from worktree.reader import WorkTreeReader


_REGULAR_MODE = 0o100644
_EXEC_MODE = 0o100755
_ANY_EXEC = 0o111


class ObjectStoreContentSource:
    def __init__(self, store: ObjectStore) -> None:
        self._store = store

    def read_bytes(self, entry: SnapshotEntry) -> bytes:
        return read_object(entry.oid, self._store).body


class WorkTreeContentSource:
    def __init__(self, reader: WorkTreeReader) -> None:
        self._reader = reader

    def read_bytes(self, entry: SnapshotEntry) -> bytes:
        return self._reader.read(entry.path)


def snapshot_from_index(idx: Index) -> dict[str, SnapshotEntry]:
    return {
        e.path: SnapshotEntry(
            path=e.path,
            mode=e.mode,
            oid=e.oid,
            display_oid=e.oid,
        )
        for e in idx.entries()
    }


def snapshot_from_worktree(
    paths: Iterable[str],
    reader: WorkTreeReader,
) -> dict[str, SnapshotEntry]:
    out: dict[str, SnapshotEntry] = {}
    for path in paths:
        if not reader.exists(path):
            continue
        data = reader.read(path)
        st = reader.stat(path)
        mode = _EXEC_MODE if st.mode & _ANY_EXEC else _REGULAR_MODE
        oid = produce_oid(encode_object(data, "blob"))
        out[path] = SnapshotEntry(
            path=path,
            mode=mode,
            oid=oid,
            display_oid=ZERO_OID,
        )
    return out


def snapshot_from_tree(
    tree_oid: str,
    objects: ObjectStore,
    recursive: bool = True,
) -> dict[str, SnapshotEntry]:
    tree_obj = read_object(tree_oid, objects)
    if tree_obj.type != "tree":
        raise ObjectCorruptError(tree_oid, f"expected tree, got {tree_obj.type}")

    if recursive:
        entries = TreeFlattener(objects).flatten(tree_obj)
        return {
            e.path: SnapshotEntry(
                path=e.path,
                mode=e.mode,
                oid=e.oid,
                display_oid=e.oid,
            )
            for e in entries
        }

    try:
        shallow = decode_tree(tree_obj.body)
    except ValueError as e:
        raise ObjectCorruptError(tree_oid, e) from e

    return {
        e.name: SnapshotEntry(
            path=e.name,
            mode=e.mode,
            oid=e.oid,
            display_oid=e.oid,
        )
        for e in shallow
    }
