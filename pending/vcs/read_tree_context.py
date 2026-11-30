from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.object_store import ObjectStore


@dataclass(frozen=True)
class ReadTreeContext:
    index:   IndexStore
    objects: ObjectStore


