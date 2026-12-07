from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.object_store import ObjectStore
from worktree.writer import WorkTreeWriter


@dataclass(frozen=True)
class CheckoutIndexContext:
    index:   IndexStore
    objects: ObjectStore
    writer:  WorkTreeWriter

