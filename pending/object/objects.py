from __future__ import annotations

from dataclasses import dataclass

from errors.errors import (
    ObjectCorruptError,
    ObjectNotFoundError,
    InvalidOidError,
    AmbiguousOidError
)
from object.object_codec import decode_object, is_valid_oid
from object.object_store import ObjectStore

MIN_PREFIX_LEN = 4
_MAX_CANDIDATES = 5 # cap for erro messages, matches git's behavior


@dataclass(frozen=True)
class Object:
    oid: str
    type: str
    body: bytes

    @property
    def size(self) -> int:
        return len(self.body)


def read_object(oid: str, store: ObjectStore) -> Object:
    if not is_valid_oid(oid):
        raise ObjectNotFoundError(f"not a valid object name: {oid}")
    try:
        store_bytes = store.read(oid)
    except FileNotFoundError:
        raise ObjectNotFoundError(f"object not found: {oid}") from None
    try:
        obj_type, body = decode_object(store_bytes)
    except ValueError as e:
        raise ObjectCorruptError(oid, e) from e
    return Object(oid=oid, type=obj_type, body=body)


def resolve_oid(prefix: str, store: ObjectStore) -> str:
    if not isinstance(prefix, str) or not prefix:
        raise InvalidOidError(prefix, "empty")
    prefix = prefix.lower()
    if not all(c in "0123456789abcdef" for c in prefix):
        raise InvalidOidError(prefix, "contains non-hex characters")
    if len(prefix) < MIN_PREFIX_LEN:
        raise InvalidOidError(prefix, f"too short (minimum {MIN_PREFIX_LEN} characters)")
    if len(prefix) > 40:
        raise InvalidOidError(prefix, "longer than 40 characters")

    if len(prefix) == 40:
        if store.exists(prefix):
            return prefix
        raise ObjectNotFoundError(f"object not found: {prefix}")

    candidates: list[str] = []
    for oid in store.scan(prefix):
        candidates.append(oid)
        if len(candidates) >= _MAX_CANDIDATES:
            break

    if not candidates:
        raise ObjectNotFoundError(f"object not found: {prefix}")
    if len(candidates) > 1:
        raise AmbiguousOidError(prefix, candidates)
    return candidates[0]
