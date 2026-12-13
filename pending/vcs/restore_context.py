from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.commit_reader import CommitReader
from object.object_store import ObjectStore
from revision.resolver import RevisionResolver
from worktree.writer import WorkTreeWriter


@dataclass(frozen=True)
class RestoreContext:
    index:    IndexStore
    objects:  ObjectStore
    commits:  CommitReader
    resolver: RevisionResolver
    writer:   WorkTreeWriter

