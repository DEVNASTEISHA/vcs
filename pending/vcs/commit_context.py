from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from index.index_store import IndexStore
from object.commit_reader import CommitReader
from object.object_store import ObjectStore
from refs.ref_lookup import RefLookup
from refs.ref_writer import RefWriter
from vcs.update_index_context import UpdateIndexContext


@dataclass(frozen=True)
class CommitContext:
    update_index: UpdateIndexContext   # index + blobs + worktree
    objects:      ObjectStore
    refs:         RefLookup
    refs_writer:  RefWriter
    commits:      CommitReader
    root:         Path

