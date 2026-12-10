# commands/diff_index.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from diff.cli import (
    DiffOutputOptions,
    compute_exit_code,
    normalize_diff_pathspec,
    select_formatter,
    try_parse_output_flag,
)
from diff.engine import diff_snapshots, matches_pathspecs
from diff.snapshots import (
    ObjectStoreContentSource,
    WorkTreeContentSource,
    snapshot_from_index,
    snapshot_from_tree,
    snapshot_from_worktree,
)
from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    IndexCorruptError,
    InvalidOidError,
    MissingObjectError,
    ObjectCorruptError,
    ObjectNotFoundError,
    PathConflictError,
    RefCorruptError,
    RevisionResolveError,
)
from index.index_manager import IndexManager
from object.objects import read_object
from vcs.diff_index_context import DiffIndexContext


# ---- args ------------------------------------------------------------------

@dataclass
class DiffIndexArgs:
    tree_ish: str
    cached: bool = False
    output: DiffOutputOptions = field(default_factory=DiffOutputOptions)
    pathspecs: list[str] = field(default_factory=list)


# ---- parser ----------------------------------------------------------------

def parse_diff_index(argv: list[str]) -> DiffIndexArgs:
    output = DiffOutputOptions()
    cached = False
    tree_ish: str | None = None
    pathspecs: list[str] = []
    seen_dashdash = False
    i = 0

    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            if tree_ish is None:
                tree_ish = token
            else:
                pathspecs.append(normalize_diff_pathspec(token, "diff-index"))
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token == "--cached":
            cached = True
            i += 1
            continue

        next_i = try_parse_output_flag(argv, i, output, "diff-index")
        if next_i is not None:
            i = next_i
            continue

        if token.startswith("-"):
            raise ArgParseError(f"diff-index: unknown flag: {token}")

        if tree_ish is None:
            tree_ish = token
        else:
            pathspecs.append(normalize_diff_pathspec(token, "diff-index"))
        i += 1

    if tree_ish is None:
        raise ArgParseError("diff-index: missing <tree-ish>")

    return DiffIndexArgs(
        tree_ish=tree_ish,
        cached=cached,
        output=output,
        pathspecs=pathspecs,
    )


# ---- run -------------------------------------------------------------------

def _resolve_tree_oid(rev: str, ctx: DiffIndexContext) -> str:
    oid = ctx.resolver.resolve(rev)
    obj = read_object(oid, ctx.objects)
    if obj.type == "tree":
        return oid
    if obj.type == "commit":
        return ctx.commits.read_commit(oid).tree
    raise RevisionResolveError(rev, f"expected tree or commit, got {obj.type}")


def run_diff_index(
    args: DiffIndexArgs,
    ctx: DiffIndexContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        idx = IndexManager(ctx.index).load()
        tree_oid = _resolve_tree_oid(args.tree_ish, ctx)
        left = snapshot_from_tree(tree_oid, ctx.objects, recursive=True)

        if args.cached:
            right = snapshot_from_index(idx)
            right_content = ObjectStoreContentSource(ctx.objects)
        else:
            idx_snap = snapshot_from_index(idx)
            candidate_paths = sorted(
                p
                for p in (set(left.keys()) | set(idx_snap.keys()))
                if matches_pathspecs(p, args.pathspecs)
            )
            right = snapshot_from_worktree(candidate_paths, ctx.worktree)
            right_content = WorkTreeContentSource(ctx.worktree)

        records = diff_snapshots(left, right, args.pathspecs)
        formatter = select_formatter(
            args.output,
            ObjectStoreContentSource(ctx.objects),
            right_content,
        )
        formatter.format(records, out)
    except (
        ArgParseError,
        RevisionResolveError,
        InvalidOidError,
        ObjectNotFoundError,
        AmbiguousOidError,
        ObjectCorruptError,
        RefCorruptError,
        IndexCorruptError,
        MissingObjectError,
        PathConflictError,
        OSError,
    ) as e:
        print(f"diff-index: {e}", file=err)
        return 128

    return compute_exit_code(args.output, records)
