"""
DESCRIPTION

`DiffTreeContext` is the bundle of protocols `diff-tree` needs:
- `objects`  : `ObjectStore` to read tree and blob objects.
- `commits`  : `CommitReader` to read commit parents and root trees.
- `resolver` : `RevisionLookup` to resolve `<tree-ish>` expressions.

Intentionally excludes `IndexStore` and `WorkTreeReader` (ISP):
`diff-tree` operates purely on the object database.
"""

# vcs/diff_tree_context.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from object.commit_reader import CommitReader
from object.object_store import ObjectStore


class RevisionLookup(Protocol):
    def resolve(self, expr: str) -> str: ...


@dataclass(frozen=True)
class DiffTreeContext:
    objects: ObjectStore
    commits: CommitReader
    resolver: RevisionLookup
