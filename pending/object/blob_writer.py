"""
ABSTRACTION:

BlobWriter (Protocol):
    write_blob(data: bytes) -> str       # returns 40-hex oid

ObjectStoreBlobWriter(store: ObjectStore) : BlobWriter

Mutation sources need to turn file bytes into a stored blob and
+ get back an oid. Without this seam, every source would call
+ `hash_and_maybe_store(data, "blob", write=True, store) directly.
`BlobWriter` collapses that into one intent-revealing verb: "*store
+ this blob, give me its oid.*"

object owns this, because this is an object-layer concept. `index/`
imports from `object/`, never the revers.

The concrete `ObjectStoreBlobWriter` is a one-liner over `hash_and_
+maybe_store`, so the DIP cost is literally ~8 lines.
"""

# object/blob_writer.py
from __future__ import annotations

from typing import Protocol

from object.object_store import ObjectStore, hash_and_maybe_store


class BlobWriter(Protocol):
    def write_blob(self, data: bytes) -> str: ...


class ObjectStoreBlobWriter:
    def __init__(self, store: ObjectStore) -> None:
        self._store = store

    def write_blob(self, data: bytes) -> str:
        return hash_and_maybe_store(
            data, object_type="blob", write=True, object_store=self._store
        )


