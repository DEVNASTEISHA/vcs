"""
DESCRIPTION

`DiffFilesContext` is the bundle of protocols `diff-files` needs:
- `index`    : `IndexStore` to load the current index (via `IndexManager`).
- `objects`  : `ObjectStore` to read staged blobs when rendering `-p` patches.
- `worktree` : `WorkTreeReader` to inspect and read working-tree files.
"""

# vcs/diff_files_context.py
from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.object_store import ObjectStore
from worktree.reader import WorkTreeReader


@dataclass(frozen=True)
class DiffFilesContext:
    index: IndexStore
    objects: ObjectStore
    worktree: WorkTreeReader
