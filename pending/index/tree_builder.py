# index/tree_builder.py
"""
Build a tree object graph from the current index.

Partitions entries by path components into a directory trie, writes each
directory bottom-up via `hash_and_store_tree`, returns the root tree oid.

- existence check: every blob oid in the index must exist in the object store
- gitlink modes (0o040000 from --index-info) are rejected: not modeled
- file/directory name clashes are rejected
- empty index -> empty tree (per recon: "write-tree is willing to write empty tree")
"""
from __future__ import annotations

from dataclasses import dataclass, field

from errors.errors import MissingObjectError, PathConflictError
from index.index import Index
from index.index_entry import IndexEntry
from object.object_store import ObjectStore
from object.tree_codec import TREE_MODE, TreeEntry
from object.tree_writer import hash_and_store_tree

_GITLINK_MODE = 0o040000


@dataclass
class _Dir:
    files:   dict[str, tuple[int, str]] = field(default_factory=dict)  # name -> (mode, oid)
    subdirs: dict[str, "_Dir"]          = field(default_factory=dict)


class TreeBuilder:
    def __init__(self, objects: ObjectStore) -> None:
        self._objects = objects

    def build(self, index: Index) -> str:
        root = _Dir()
        for entry in index.entries():
            self._insert(root, entry)
        return self._write(root)

    # ---- insert ----------------------------------------------------------

    def _insert(self, root: _Dir, entry: IndexEntry) -> None:
        if entry.mode == _GITLINK_MODE:
            raise PathConflictError(entry.path, "submodule modes are not modeled")
        if not self._objects.exists(entry.oid):
            raise MissingObjectError(entry.oid)

        *dirs, name = entry.path.split("/")
        node = root
        for part in dirs:
            if part in node.files:
                raise PathConflictError(
                    entry.path, f"directory name {part!r} clashes with a file"
                )
            sub = node.subdirs.get(part)
            if sub is None:
                sub = _Dir()
                node.subdirs[part] = sub
            node = sub
        if name in node.subdirs:
            raise PathConflictError(
                entry.path, f"file name {name!r} clashes with a directory"
            )
        node.files[name] = (entry.mode, entry.oid)

    # ---- write -----------------------------------------------------------

    def _write(self, node: _Dir) -> str:
        entries: list[TreeEntry] = []
        for name, (mode, oid) in node.files.items():
            entries.append(TreeEntry(mode=mode, name=name, oid=oid))
        for name, sub in node.subdirs.items():
            entries.append(TreeEntry(
                mode=TREE_MODE, name=name, oid=self._write(sub),
            ))
        return hash_and_store_tree(entries, self._objects)


