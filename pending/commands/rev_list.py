# commands/rev_list.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, TextIO

from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    InvalidOidError,
    ObjectCorruptError,
    ObjectNotFoundError,
    RefCorruptError,
)
from object.commit_walker import CommitWalker, WalkOptions
from object.objects import resolve_oid
from vcs.rev_list_context import RevListContext


# ---- args ------------------------------------------------------------------

@dataclass
class RevListArgs:
    commit: str
    max_count: int | None = None
    skip: int = 0
    reverse: bool = False
    count: bool = False

    def validate(self) -> str | None:
        if not self.commit:
            return "missing <commit>"
        if self.max_count is not None and self.max_count < 0:
            return f"max-count must be >= 0, got {self.max_count}"
        if self.skip < 0:
            return f"skip must be >= 0, got {self.skip}"
        return None


# ---- parser ----------------------------------------------------------------

def parse_rev_list(argv: list[str]) -> RevListArgs:
    max_count: int | None = None
    skip = 0
    reverse = False
    count = False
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

        if token == "--reverse":
            reverse = True
            i += 1
            continue

        if token == "--count":
            count = True
            i += 1
            continue

        if token in ("-n", "--max-count"):
            if i + 1 >= len(argv):
                raise ArgParseError(f"rev-list: missing value for {token}")
            max_count = _parse_int(token, argv[i + 1])
            i += 2
            continue

        if token.startswith("--max-count="):
            max_count = _parse_int("--max-count", token[len("--max-count=") :])
            i += 1
            continue

        if token.startswith("-n") and len(token) > 2:
            max_count = _parse_int("-n", token[2:])
            i += 1
            continue

        if token == "--skip":
            if i + 1 >= len(argv):
                raise ArgParseError("rev-list: missing value for --skip")
            skip = _parse_int("--skip", argv[i + 1])
            i += 2
            continue

        if token.startswith("--skip="):
            skip = _parse_int("--skip", token[len("--skip=") :])
            i += 1
            continue

        if token.startswith("-"):
            raise ArgParseError(f"rev-list: unknown flag: {token}")

        positionals.append(token)
        i += 1

    if len(positionals) != 1:
        raise ArgParseError("rev-list: expected exactly one <commit>")

    return RevListArgs(
        commit=positionals[0],
        max_count=max_count,
        skip=skip,
        reverse=reverse,
        count=count,
    )


def _parse_int(flag: str, raw: str) -> int:
    try:
        return int(raw)
    except ValueError:
        raise ArgParseError(
            f"rev-list: {flag} expects an integer, got {raw!r}"
        ) from None


# ---- formatting (OCP) ------------------------------------------------------

class RevListFormatter(Protocol):
    def format(self, oids: list[str], out: TextIO) -> None: ...


class OidListFormatter:
    def format(self, oids: list[str], out: TextIO) -> None:
        for oid in oids:
            print(oid, file=out)


class CountFormatter:
    def format(self, oids: list[str], out: TextIO) -> None:
        print(len(oids), file=out)


def _select_formatter(args: RevListArgs) -> RevListFormatter:
    if args.count:
        return CountFormatter()
    return OidListFormatter()


# ---- run -------------------------------------------------------------------

def _resolve_start(rev: str, ctx: RevListContext, err: TextIO) -> str | None:
    try:
        ref_oid = ctx.refs.resolve(rev)
    except ArgParseError:
        is_ref = False
        ref_oid = None
    except RefCorruptError as e:
        print(f"rev-list: {e}", file=err)
        return None
    else:
        is_ref = True

    if is_ref:
        if ref_oid is None:
            print(f"rev-list: ref '{rev}' has no commits yet", file=err)
            return None
        return ref_oid

    try:
        return resolve_oid(rev, ctx.objects)
    except (InvalidOidError, ObjectNotFoundError, AmbiguousOidError) as e:
        print(f"rev-list: {e}", file=err)
        return None


def run_rev_list(
    args: RevListArgs,
    ctx: RevListContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"rev-list: {error}", file=err)
        return 1

    start_oid = _resolve_start(args.commit, ctx, err)
    if start_oid is None:
        return 1

    options = WalkOptions(
        max_count=args.max_count,
        skip=args.skip,
        reverse=args.reverse,
    )

    try:
        oids = CommitWalker(ctx.commits).walk(start_oid, options)
    except (ObjectNotFoundError, ObjectCorruptError) as e:
        print(f"rev-list: {e}", file=err)
        return 1

    _select_formatter(args).format(oids, out)
    return 0
