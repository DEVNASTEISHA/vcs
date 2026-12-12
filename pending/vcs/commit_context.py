from __future__ import annotations

from dataclasses import dataclass

from index.index_store import IndexStore
from object.commit_reader import CommitReader
from object.object_store import ObjectStore
from refs.ref_lookup import RefLookup
from refs.ref_writer import RefWriter


@dataclass(frozen=True)
class CommitContext:
    index:       IndexStore
    objects:     ObjectStore
    refs:        RefLookup
    refs_writer: RefWriter
    commits:     CommitReader


