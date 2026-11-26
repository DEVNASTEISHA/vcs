# commands/write_tree.py
from __future__ import annotations

from dataclasses import dataclass
from typing import TextIO

from errors.errors import (
    ArgParseError,
    IndexCorruptError,
    MissingObjectError,
    PathConflictError,
)
from index.index_manager import IndexManager
from index.tree_builder import TreeBuilder
from vcs.write_tree_context import WriteTreeContext


@dataclass
class WriteTreeArgs:
    pass


def parse_write_tree(argv: list[str]) -> WriteTreeArgs:
    seen_dashdash = False
    for token in argv:
        if seen_dashdash:
            raise ArgParseError(f"write-tree: unexpected argument: {token}")
        if token == "--":
            seen_dashdash = True
            continue
        if token.startswith("-"):
            raise ArgParseError(f"write-tree: unknown flag: {token}")
        raise ArgParseError(f"write-tree: unexpected argument: {token}")
    return WriteTreeArgs()


def run_write_tree(
    args: WriteTreeArgs,
    ctx: WriteTreeContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        idx = IndexManager(ctx.index).load()
    except IndexCorruptError as e:
        print(f"write-tree: {e}", file=err)
        return 1

    try:
        oid = TreeBuilder(ctx.objects).build(idx)
    except (MissingObjectError, PathConflictError) as e:
        print(f"write-tree: {e}", file=err)
        return 1

    print(oid, file=out)
    return 0


