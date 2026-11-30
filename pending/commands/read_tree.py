from __future__ import annotations

from dataclasses import dataclass
from typing import TextIO

from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    IndexEncodeError,
    InvalidOidError,
    MissingObjectError,
    ObjectCorruptError,
    ObjectNotFoundError,
    PathConflictError,
)
from index.index import Index
from index.index_manager import IndexManager
from index.tree_flattener import TreeFlattener
from object.objects import read_object, resolve_oid
from vcs.read_tree_context import ReadTreeContext


@dataclass
class ReadTreeArgs:
    tree:    str | None = None
    empty:   bool = False
    dry_run: bool = False
    quiet:   bool = False

    def validate(self) -> str | None:
        if self.empty and self.tree is not None:
            return "--empty and <tree-ish> are mutually exclusive"
        if not self.empty and self.tree is None:
            return "expected --empty or <tree-ish>"
        return None


def parse_read_tree(argv: list[str]) -> ReadTreeArgs:
    args = ReadTreeArgs()
    positionals: list[str] = []
    seen_dashdash = False

    for token in argv:
        if seen_dashdash:
            positionals.append(token)
            continue
        if token == "--":
            seen_dashdash = True
            continue
        if token in ("-n", "--dry-run"):
            args.dry_run = True
            continue
        if token in ("-q", "--quiet"):
            args.quiet = True
            continue
        if token == "--empty":
            args.empty = True
            continue
        if token.startswith("-"):
            raise ArgParseError(f"read-tree: unknown flag: {token}")
        positionals.append(token)

    if len(positionals) > 1:
        raise ArgParseError("read-tree: expected at most one <tree-ish>")
    if positionals:
        args.tree = positionals[0]
    return args


def run_read_tree(
    args: ReadTreeArgs,
    ctx: ReadTreeContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"read-tree: {error}", file=err)
        return 1

    if args.empty:
        entries = []
    else:
        try:
            oid = resolve_oid(args.tree, ctx.objects)
            obj = read_object(oid, ctx.objects)
        except (
            InvalidOidError,
            ObjectNotFoundError,
            AmbiguousOidError,
            ObjectCorruptError,
        ) as e:
            print(f"read-tree: {e}", file=err)
            return 1

        if obj.type != "tree":
            print(f"read-tree: {oid} is a {obj.type}, not a tree", file=err)
            return 1

        try:
            entries = TreeFlattener(ctx.objects).flatten(obj)
        except (MissingObjectError, PathConflictError, ObjectCorruptError) as e:
            print(f"read-tree: {e}", file=err)
            return 1

    if args.dry_run:
        return 0

    try:
        IndexManager(ctx.index).save(Index(entries))
    except (IndexEncodeError, OSError) as e:
        print(f"read-tree: {e}", file=err)
        return 1
    return 0


