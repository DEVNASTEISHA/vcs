# object/tree_writer.py
"""
[TreeEntry] -> stored tree object -> oid.

Mirror of `blob_writer.write_blob`, for trees. Kept as a named
function so `TreeBuilder` says *what* it wants, not *how* to encode+hash+store.
"""
from __future__ import annotations

from collections.abc import Iterable

from object.object_store import ObjectStore, hash_and_maybe_store
from object.tree_codec import TreeEntry, encode_tree


def hash_and_store_tree(entries: Iterable[TreeEntry], store: ObjectStore) -> str:
    return hash_and_maybe_store(encode_tree(entries), "tree", True, store)
