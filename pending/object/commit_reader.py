"""
ABSTRACTION

ParsedCommit (frozen):
    oid       : str               # 40-hex commit oid
    tree      : str               # 40-hex root tree oid
    parents   : tuple[str, ...]   # 0 or more 40-hex parent commit oids
    author    : Signature
    committer : Signature
    message   : bytes

CommitReader (Protocol):
    read_commit(oid: str) -> ParsedCommit

ObjectStoreCommitReader(store: ObjectStore) : CommitReader

DESCRIPTION

Decodes stored `commit` objects into structured `ParsedCommit` values.
Mirror of `commit_format.encode_commit`. Strictly expects full 40-hex
oids (never resolves prefixes — prefix resolution belongs at the CLI edge).
"""

# object/commit_reader.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from errors.errors import InvalidCommitSignatureError, ObjectCorruptError
from object.commit_format import Signature, parse_internal_date
from object.object_codec import is_valid_oid
from object.object_store import ObjectStore
from object.objects import read_object


@dataclass(frozen=True)
class ParsedCommit:
    oid: str
    tree: str
    parents: tuple[str, ...]
    author: Signature
    committer: Signature
    message: bytes


class CommitReader(Protocol):
    def read_commit(self, oid: str) -> ParsedCommit: ...


class ObjectStoreCommitReader:
    def __init__(self, store: ObjectStore) -> None:
        self._store = store

    def read_commit(self, oid: str) -> ParsedCommit:
        obj = read_object(oid, self._store)
        if obj.type != "commit":
            raise ObjectCorruptError(oid, f"expected commit, got {obj.type}")
        try:
            return decode_commit(oid, obj.body)
        except ValueError as e:
            raise ObjectCorruptError(oid, e) from e


def decode_commit(oid: str, body: bytes) -> ParsedCommit:
    sep = body.find(b"\n\n")
    if sep < 0:
        raise ValueError("commit_reader: missing blank line after headers")

    header_bytes = body[:sep]
    message = body[sep + 2 :]

    try:
        header_text = header_bytes.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError(f"commit_reader: headers not UTF-8: {e}") from e

    tree: str | None = None
    parents: list[str] = []
    author: Signature | None = None
    committer: Signature | None = None

    for line in header_text.split("\n"):
        if not line:
            raise ValueError("commit_reader: empty line inside headers")
        space = line.find(" ")
        if space < 0:
            raise ValueError(f"commit_reader: malformed header line: {line!r}")

        key, value = line[:space], line[space + 1 :]

        if key == "tree":
            if tree is not None:
                raise ValueError("commit_reader: duplicate tree header")
            if not is_valid_oid(value):
                raise ValueError(f"commit_reader: invalid tree oid: {value!r}")
            tree = value
        elif key == "parent":
            if not is_valid_oid(value):
                raise ValueError(f"commit_reader: invalid parent oid: {value!r}")
            parents.append(value)
        elif key == "author":
            if author is not None:
                raise ValueError("commit_reader: duplicate author header")
            author = _parse_signature(value)
        elif key == "committer":
            if committer is not None:
                raise ValueError("commit_reader: duplicate committer header")
            committer = _parse_signature(value)

    if tree is None:
        raise ValueError("commit_reader: missing tree header")
    if author is None:
        raise ValueError("commit_reader: missing author header")
    if committer is None:
        raise ValueError("commit_reader: missing committer header")

    return ParsedCommit(
        oid=oid,
        tree=tree,
        parents=tuple(parents),
        author=author,
        committer=committer,
        message=message,
    )


def _parse_signature(raw: str) -> Signature:
    gt = raw.rfind(">")
    lt = raw.rfind("<", 0, gt) if gt > 0 else -1
    if lt < 1 or gt < lt + 1 or raw[lt - 1] != " ":
        raise ValueError(f"commit_reader: malformed signature: {raw!r}")

    name = raw[: lt - 1]
    email = raw[lt + 1 : gt]
    rest = raw[gt + 1 :].strip()

    try:
        timestamp, tz_offset = parse_internal_date(rest)
    except InvalidCommitSignatureError as e:
        raise ValueError(f"commit_reader: {e}") from e

    return Signature(
        name=name,
        email=email,
        timestamp=timestamp,
        tz_offset=tz_offset,
    )
