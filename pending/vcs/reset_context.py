from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.commit_reader import CommitReader
from object.object_store import ObjectStore
from refs.ref_lookup import RefLookup
from refs.ref_writer import RefWriter
from revision.resolver import RevisionResolver
from worktree.writer import WorkTreeWriter


@dataclass(frozen=True)
class ResetContext:
    index:       IndexStore
    objects:     ObjectStore
    commits:     CommitReader
    refs:        RefLookup
    refs_writer: RefWriter
    writer:      WorkTreeWriter
    resolver:    RevisionResolver


