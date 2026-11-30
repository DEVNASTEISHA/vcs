from __future__ import annotations

from errors.errors import MissingObjectError, ObjectCorruptError, PathConflictError
from index.index_entry import EMPTY_STAT, IndexEntry
from object.object_store import ObjectStore
from object.objects import Object, read_object
from object.tree_codec import TREE_MODE, decode_tree

_GITLINK_MODE = 0o160000


class TreeFlattener:
    def __init__(self, objects: ObjectStore) -> None:
        self._objects = objects

    def flatten(self, tree: Object) -> list[IndexEntry]:
        out: list[IndexEntry] = []
        self._walk(tree, "", out)
        return out

    def _walk(self, tree: Object, prefix: str, out: list[IndexEntry]) -> None:
        try:
            entries = decode_tree(tree.body)
        except ValueError as e:
            raise ObjectCorruptError(tree.oid, e) from e

        for entry in entries:
            path = prefix + entry.name
            if entry.mode == _GITLINK_MODE:
                raise PathConflictError(path, "submodule modes are not modeled")
            if entry.mode == TREE_MODE:
                sub = read_object(entry.oid, self._objects)
                self._walk(sub, path + "/", out)
                continue
            if not self._objects.exists(entry.oid):
                raise MissingObjectError(entry.oid)
            out.append(IndexEntry(
                path=path, oid=entry.oid, mode=entry.mode, stat=EMPTY_STAT,
            ))


