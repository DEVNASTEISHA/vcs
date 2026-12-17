# commands/diff.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from commands.diff_files import DiffFilesArgs, run_diff_files
from commands.diff_index import DiffIndexArgs, run_diff_index
from commands.diff_tree import DiffTreeArgs, run_diff_tree
from diff.cli import (
    DiffOutputOptions,
    compute_exit_code,
    normalize_diff_pathspec,
    select_formatter,
    try_parse_output_flag,
)
from diff.engine import diff_snapshots
from diff.snapshots import ObjectStoreContentSource, snapshot_from_index
from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    IndexCorruptError,
    InvalidOidError,
    ObjectCorruptError,
    ObjectNotFoundError,
    RefCorruptError,
    RevisionResolveError,
)
from index.index_manager import IndexManager
from vcs.diff_context import DiffContext


_FORBIDDEN = frozenset({
    "-M",
    "-C",
    "-B",
    "--color",
    "--word-diff",
    "--stat",
    "--numstat",
    "--no-index",
})


# ---- args ------------------------------------------------------------------

@dataclass
class DiffArgs:
    cached: bool = False
    output: DiffOutputOptions = field(
        default_factory=lambda: DiffOutputOptions(format_mode="patch")
    )
    before_dashdash: list[str] = field(default_factory=list)
    after_dashdash: list[str] = field(default_factory=list)


# ---- parser ----------------------------------------------------------------

def parse_diff(argv: list[str]) -> DiffArgs:
    args = DiffArgs()
    seen_dashdash = False
    i = 0

    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            args.after_dashdash.append(normalize_diff_pathspec(token, "diff"))
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token in ("--cached", "--staged"):
            args.cached = True
            i += 1
            continue

        if token in _FORBIDDEN:
            raise ArgParseError(f"diff: unsupported flag: {token}")

        next_i = try_parse_output_flag(argv, i, args.output, "diff")
        if next_i is not None:
            i = next_i
            continue

        if token.startswith("-"):
            raise ArgParseError(f"diff: unknown flag: {token}")

        args.before_dashdash.append(token)
        i += 1

    return args


# ---- revision/pathspec disambiguation --------------------------------------

def _is_ref_name(token: str) -> bool:
    return token in ("HEAD", "refs/heads/main")


def _is_unborn_ref(token: str, ctx: DiffContext) -> bool:
    if not _is_ref_name(token):
        return False
    return ctx.refs.resolve(token) is None


def _looks_like_revision(token: str, ctx: DiffContext) -> bool:
    if _is_ref_name(token):
        return True
    try:
        ctx.diff_index.resolver.resolve(token)
        return True
    except (
        ArgParseError,
        RevisionResolveError,
        InvalidOidError,
        ObjectNotFoundError,
        AmbiguousOidError,
        ObjectCorruptError,
        RefCorruptError,
    ):
        return False


def _split_revs_and_paths(
    args: DiffArgs,
    ctx: DiffContext,
) -> tuple[list[str], list[str]]:
    revs: list[str] = []
    paths: list[str] = []
    max_revs = 1 if args.cached else 2

    idx = 0
    while idx < len(args.before_dashdash):
        token = args.before_dashdash[idx]
        if len(revs) < max_revs and _looks_like_revision(token, ctx):
            revs.append(token)
            idx += 1
            continue

        if args.cached and len(revs) == 1 and _looks_like_revision(token, ctx):
            raise ArgParseError("diff: --cached accepts at most one <commit>")

        break

    for token in args.before_dashdash[idx:]:
        paths.append(normalize_diff_pathspec(token, "diff"))
    paths.extend(args.after_dashdash)
    return revs, paths


# ---- run -------------------------------------------------------------------

def _run_unborn_cached_diff(
    args: DiffArgs,
    pathspecs: list[str],
    ctx: DiffContext,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        idx = IndexManager(ctx.diff_index.index).load()
        right = snapshot_from_index(idx)
        records = diff_snapshots({}, right, pathspecs)
        content = ObjectStoreContentSource(ctx.diff_index.objects)
        formatter = select_formatter(args.output, content, content)
        formatter.format(records, out)
    except (IndexCorruptError, ObjectNotFoundError, ObjectCorruptError, OSError) as e:
        print(f"diff: {e}", file=err)
        return 128
    return compute_exit_code(args.output, records)


def run_diff(
    args: DiffArgs,
    ctx: DiffContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        revs, pathspecs = _split_revs_and_paths(args, ctx)
    except (ArgParseError, RefCorruptError) as e:
        print(f"diff: {e}", file=err)
        return 1

    if args.cached:
        target = revs[0] if revs else "HEAD"
        try:
            unborn = _is_unborn_ref(target, ctx)
        except RefCorruptError as e:
            print(f"diff: {e}", file=err)
            return 128
        if unborn:
            return _run_unborn_cached_diff(args, pathspecs, ctx, out, err)
        return run_diff_index(
            DiffIndexArgs(
                tree_ish=target,
                cached=True,
                output=args.output,
                pathspecs=pathspecs,
            ),
            ctx.diff_index,
            stdin,
            out,
            err,
        )

    if len(revs) == 0:
        return run_diff_files(
            DiffFilesArgs(output=args.output, pathspecs=pathspecs),
            ctx.diff_files,
            stdin,
            out,
            err,
        )

    if len(revs) == 1:
        return run_diff_index(
            DiffIndexArgs(
                tree_ish=revs[0],
                cached=False,
                output=args.output,
                pathspecs=pathspecs,
            ),
            ctx.diff_index,
            stdin,
            out,
            err,
        )

    return run_diff_tree(
        DiffTreeArgs(
            rev_a=revs[0],
            rev_b=revs[1],
            recursive=True,
            output=args.output,
            pathspecs=pathspecs,
        ),
        ctx.diff_tree,
        stdin,
        out,
        err,
    )
