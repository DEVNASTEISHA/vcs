"""Encode+hash+store a commit object. Mirror of `hash_and_store_tree`.

Message composition and cleanup belong to each caller (commit-tree uses
per-message rstrip; commit uses git 'strip' mode). This module takes
pre-composed message bytes.
"""
from __future__ import annotations

from errors.errors import InvalidCommitSignatureError  # noqa: F401 (re-export)
from object.commit_format import encode_commit, load_signature
from object.object_store import ObjectStore, hash_and_maybe_store


def hash_and_store_commit(
    tree_oid: str,
    parent_oids: list[str],
    message: bytes,
    store: ObjectStore,
) -> str:
    """Build a commit object, hash it, store it, return the 40-hex oid.

    Raises:
        InvalidCommitSignatureError  VCS_AUTHOR_* / VCS_COMMITTER_* env vars malformed
        OSError                       write failure
    """
    author = load_signature("author")
    committer = load_signature("committer")
    body = encode_commit(tree_oid, parent_oids, author, committer, message)
    return hash_and_maybe_store(body, "commit", write=True, object_store=store)


