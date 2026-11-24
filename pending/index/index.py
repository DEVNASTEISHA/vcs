"""
ABSTRACT:

Index:
    add(entry: IndexEntry)       -> Bool      # upsert by path
    remove(path: str)            -> bool      # True if it existed
    get(path: str)               -> IndexEntry | None
    contains(path: str)          -> bool
    entries()                    -> Iterable[IndexEntry]   # path-sorted
    __len__()                    -> int
    __iter__()                   -> Iterator[IndexEntry]

This is a collection (in-memory state) of the index.
Bool return value for `add(entry: IndexEntry)` is helpful --verbose: `True` if newly inserted,
+ `False` if replaced.

DESCRIPTION:

Basically an in-memory data-structure. A collection of the index entries, keyed by path. It's the object that the whole
+ stack manipulates. Sources mutate it, manager loads/saves it, codec turns it into bytes or
+ read it from the memory.

Depends on `IndexEntry`.

WHAT IT OFFERS:

- `add(entry) -> bool`: upset (update & insert) by path. `Tru` if newly inserted, `False` if only updated.
- `remove(path) -> bool`: `True` if it existed.
- `get(path), contains(path)`: lookups.
- `entries()`: path-sorted, so every consumer gets deterministic order for free.
"""

# index/index.py
from __future__ import annotations

from collections.abc import Iterable, Iterator

from index.index_entry import IndexEntry


class Index:
    """
    In-memory collection of index entries, keyed by path.

    Pure data structure: no I/O, no encoding, no policy.
    Persistence lives in IndexManager; contracts live in codec and sources.
    """

    def __init__(self, entries: Iterable[IndexEntry] = ()) -> None:
        self._by_path: dict[str, IndexEntry] = {}
        for entry in entries:
            self._by_path[entry.path] = entry

    # ---- mutation ----------------------------------------------------------

    def add(self, entry: IndexEntry) -> bool:
        """Insert or replace `entry` by path. Returns True if newly inserted."""
        is_new = entry.path not in self._by_path
        self._by_path[entry.path] = entry
        return is_new

    def remove(self, path: str) -> bool:
        """Remove `path` if present. Returns True if it existed."""
        return self._by_path.pop(path, None) is not None

    # ---- query -------------------------------------------------------------

    def get(self, path: str) -> IndexEntry | None:
        return self._by_path.get(path)

    def contains(self, path: str) -> bool:
        return path in self._by_path

    def entries(self) -> Iterable[IndexEntry]:
        return sorted(self._by_path.values(), key=lambda e: e.path)

    # ---- dunder ------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._by_path)

    def __iter__(self) -> Iterator[IndexEntry]:
        return iter(self.entries())


