"""
ABSTRACTION:

IndexManager(store: IndexStore):
    load()          -> Index    # empty Index if store has no file
    save(idx: Index) -> None     # encode + write

DESCRIPTION:

The thing that turns the index file into an `Index` object, and turns
+ an `Index` object back into the index file.

- `load()`: reads the file, decodes it, gives you an `Index`.
- `save(idx)`: encodes the `Index`, writes it to the file.
"""

# index/index_manager.py
from __future__ import annotations

from errors.errors import IndexNotFoundError
from index import index_codec
from index.index import Index
from index.index_store import IndexStore


class IndexManager:
    """
    Lifecycle seam between an IndexStore (bytes) and an Index (objects).

    - load() : read -> decode -> Index ; absent store becomes empty Index
    - save() : encode -> write       ; always writes, even when empty

    Corruption propagates unchanged; absence is normalized (written) to an empty Index.
    """

    def __init__(self, store: IndexStore) -> None:
        self._store = store

    def load(self) -> Index:
        try:
            raw = self._store.read()
        except IndexNotFoundError:
            return Index()
        return Index(index_codec.decode(raw))

    def save(self, idx: Index) -> None:
        self._store.write(index_codec.encode(idx.entries()))


