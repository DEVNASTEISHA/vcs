from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    InvalidOidError,
    InvalidCommitSignatureError,
    ObjectCorruptError,
    ObjectNotFoundError,
)
from object.commit_format import encode_commit, load_signature
from object.object_store import ObjectStore, hash_and_maybe_store
from object.objects import read_object, resolve_oid


@dataclass
class CommitTreeArgs:
    tree: str
    parents: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)

    def validate(self) -> str | None:
        if not self.tree:
            return "commit-tree: missing <tree>"
        if len(self.parents) > 1:
            return "commit-tree: vcs commits have at most one parent"
        return None


def parse_commit_tree(argv: list[str]) -> CommitTreeArgs:
    parents: list[str] = []
    messages: list[str] = []
    positionals: list[str] = []
    seen_dashdash = False
    i = 0

    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            positionals.append(token)
            i += 1
            continue
        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token in ("-p", "-m"):
            if i + 1 >= len(argv):
                raise ArgParseError(f"commit-tree: missing value for {token}")
            if token == "-p":
                parents.append(argv[i + 1])
            else:
                messages.append(argv[i + 1])
            i += 2
            continue

        if token in ("-F", "-S", "--gpg-sign", "--no-gpg-sign"):
            raise ArgParseError(f"commit-tree: flag not supported: {token}")
        if token.startswith("-"):
            raise ArgParseError(f"commit-tree: unknown flag: {token}")

        positionals.append(token)
        i += 1

    if len(positionals) != 1:
        raise ArgParseError("commit-tree: expected exactly one <tree>")
    return CommitTreeArgs(positionals[0], parents, messages)


def _resolve_typed(store: ObjectStore, name: str, expected_type: str, err: TextIO) -> str | None:
    try:
        oid = resolve_oid(name, store)
        obj = read_object(oid, store)
    except (
        InvalidOidError,
        ObjectNotFoundError,
        AmbiguousOidError,
        ObjectCorruptError,
    ) as e:
        print(f"commit-tree: {e}", file=err)
        return None
    if obj.type != expected_type:
        print(f"commit-tree: {oid} is a {obj.type}, not a {expected_type}", file=err)
        return None
    return oid


def _compose_message(messages: list[str], stdin: TextIO) -> bytes:
    if messages:
        cleaned = [m.rstrip("\n") for m in messages]
        return ("\n\n".join(cleaned) + "\n").encode("utf-8")
    return stdin.buffer.read()


def run_commit_tree(
    args: CommitTreeArgs,
    store: ObjectStore,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"commit-tree: {error}", file=err)
        return 1

    tree_oid = _resolve_typed(store, args.tree, "tree", err)
    if tree_oid is None:
        return 1

    parent_oids: list[str] = []
    for p in args.parents:
        p_oid = _resolve_typed(store, p, "commit", err)
        if p_oid is None:
            return 1
        parent_oids.append(p_oid)

    try:
        author = load_signature("author")
        committer = load_signature("committer")
    except InvalidCommitSignatureError as e:
        print(f"commit-tree: {e}", file=err)
        return 1

    message = _compose_message(args.messages, stdin)
    body = encode_commit(tree_oid, parent_oids, author, committer, message)
    oid = hash_and_maybe_store(body, "commit", write=True, object_store=store)
    print(oid, file=out)
    return 0


