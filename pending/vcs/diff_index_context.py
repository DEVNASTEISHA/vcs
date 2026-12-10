"""
DESCRIPTION

`DiffIndexContext` is the bundle of protocols `diff-index` needs:
- `index`    : `IndexStore` to load the current index (via `IndexManager`).
- `objects`  : `ObjectStore` to read tree and blob objects.
- `commits`  : `CommitReader` to peel commit revisions to their root tree.
- `resolver` : `RevisionLookup` to resolve `<tree-ish>` expressions (e.g. `HEAD`).
- `worktree` : `WorkTreeReader` to inspect working-tree files when `--cached` is off.
"""

# vcs/diff_index_context.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from index.index_store import IndexStore
from object.commit_reader import CommitReader
from object.object_store import ObjectStore
from worktree.reader import WorkTreeReader


class RevisionLookup(Protocol):
    def resolve(self, expr: str) -> str: ...


@dataclass(frozen=True)
class DiffIndexContext:
    index: IndexStore
    objects: ObjectStore
    commits: CommitReader
    resolver: RevisionLookup
    worktree: WorkTreeReader
