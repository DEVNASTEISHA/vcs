"""
DESCRIPTION

`RevListContext` is the bundle of protocols `rev-list` needs:
- `commits` : `CommitReader` to read and parse commit objects.
- `objects` : `ObjectStore` to resolve short OID prefixes at the CLI edge.
- `refs`    : `RefLookup` to resolve accepted ref names (e.g. `HEAD`).
"""

# vcs/rev_list_context.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from object.commit_reader import CommitReader
from object.object_store import ObjectStore


class RefLookup(Protocol):
    def resolve(self, name: str) -> str | None: ...


@dataclass(frozen=True)
class RevListContext:
    commits: CommitReader
    objects: ObjectStore
    refs: RefLookup
