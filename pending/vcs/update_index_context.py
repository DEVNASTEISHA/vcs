"""
DESCRIPtioN

`UpdateIndexContext` is the bundle of protocols `update-index` needs.

- `index`: `IndexStore`: load/save via `IndexManager`.
- `blobs`: `BlobWriter`: turn file bytes into a stored blob while staging.
- `worktree`: `WorkTreeReader`: read and stat worktree files

Three protocols in total.
"""

# vcs/update_index_context.py
from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.blob_writer import BlobWriter
from worktree.reader import WorkTreeReader


@dataclass(frozen=True)
class UpdateIndexContext:
    """Collaborators needed by `update-index`.

    All fields are protocols; `dispatch` is the only place that knows
    the concrete implementations. Fields are scoped to exactly what the
    command and its sources read:

      - index    : load/save the index (via IndexManager)
      - blobs    : write new blob objects while staging (Layer 5a)
      - worktree : read + stat worktree files (Layer 5b)

    `objects` and `vcs_dir` are intentionally absent — the BlobWriter
    already wraps the object store, and the IndexStore is already rooted
    at `.vcs/`.
    """
    index:    IndexStore
    blobs:    BlobWriter
    worktree: WorkTreeReader


