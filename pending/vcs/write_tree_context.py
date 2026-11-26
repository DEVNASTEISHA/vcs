# vcs/write_tree_context.py
from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.object_store import ObjectStore


@dataclass(frozen=True)
class WriteTreeContext:
    """Collaborators needed by `write-tree`.

    - index:   load the current index (via IndexManager)
    - objects: existence check for blob oids, and the write target for trees
    """
    index:   IndexStore
    objects: ObjectStore


