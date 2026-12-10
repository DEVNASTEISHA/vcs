# commands/diff_tree.py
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
from diff.engine import DiffRecord, diff_snapshots
from diff.snapshots import ObjectStoreContentSource, snapshot_from_tree
from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    InvalidOidError,
    MissingObjectError,
    ObjectCorruptError,
    ObjectNotFoundError,
    PathConflictError,
    RefCorruptError,
    RevisionResolveError,
)
from object.objects import read_object
from vcs.diff_tree_context import DiffTreeContext


# ---- args ------------------------------------------------------------------

@dataclass
class DiffTreeArgs:
    rev_a: str
    rev_b: str | None = None
    recursive: bool = False
    root: bool = False
    output: DiffOutputOptions = field(default_factory=DiffOutputOptions)
    pathspecs: list[str] = field(default_factory=list)

    @property
    def effective_recursive(self) -> bool:
        return self.recursive or self.output.format_mode == "patch"


# ---- parser ----------------------------------------------------------------

def parse_diff_tree(argv: list[str]) -> DiffTreeArgs:
    output = DiffOutputOptions()
    recursive = False
    root = False
    revs: list[str] = []
    pathspecs: list[str] = []
    seen_dashdash = False
    i = 0

    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            if not revs:
                revs.append(token)
            else:
                pathspecs.append(normalize_diff_pathspec(token, "diff-tree"))
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token == "-r":
            recursive = True
            i += 1
            continue

        if token == "--root":
            root = True
            i += 1
            continue

        next_i = try_parse_output_flag(argv, i, output, "diff-tree")
        if next_i is not None:
            i = next_i
            continue

        if token.startswith("-"):
            raise ArgParseError(f"diff-tree: unknown flag: {token}")

        if len(revs) < 2:
            revs.append(token)
        else:
            pathspecs.append(normalize_diff_pathspec(token, "diff-tree"))
        i += 1

    if not revs:
        raise ArgParseError("diff-tree: missing <tree-ish>")

    return DiffTreeArgs(
        rev_a=revs[0],
        rev_b=revs[1] if len(revs) == 2 else None,
        recursive=recursive,
        root=root,
        output=output,
        pathspecs=pathspecs,
    )


# ---- run -------------------------------------------------------------------

def _resolve_tree_oid(rev: str, ctx: DiffTreeContext) -> str:
    oid = ctx.resolver.resolve(rev)
    obj = read_object(oid, ctx.objects)
    if obj.type == "tree":
        return oid
    if obj.type == "commit":
        return ctx.commits.read_commit(oid).tree
    raise RevisionResolveError(rev, f"expected tree or commit, got {obj.type}")


def _compute_records(args: DiffTreeArgs, ctx: DiffTreeContext) -> list[DiffRecord]:
    recursive = args.effective_recursive

    if args.rev_b is not None:
        left_tree = _resolve_tree_oid(args.rev_a, ctx)
        right_tree = _resolve_tree_oid(args.rev_b, ctx)
        left = snapshot_from_tree(left_tree, ctx.objects, recursive=recursive)
        right = snapshot_from_tree(right_tree, ctx.objects, recursive=recursive)
        return diff_snapshots(left, right, args.pathspecs)

    oid = ctx.resolver.resolve(args.rev_a)
    obj = read_object(oid, ctx.objects)
    if obj.type != "commit":
        raise RevisionResolveError(
            args.rev_a,
            f"single-argument diff-tree requires a commit, got {obj.type}",
        )

    commit = ctx.commits.read_commit(oid)
    if commit.parents:
        parent_commit = ctx.commits.read_commit(commit.parents[0])
        left = snapshot_from_tree(parent_commit.tree, ctx.objects, recursive=recursive)
        right = snapshot_from_tree(commit.tree, ctx.objects, recursive=recursive)
        return diff_snapshots(left, right, args.pathspecs)

    if not args.root:
        return []

    right = snapshot_from_tree(commit.tree, ctx.objects, recursive=recursive)
    return diff_snapshots({}, right, args.pathspecs)


def run_diff_tree(
    args: DiffTreeArgs,
    ctx: DiffTreeContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        records = _compute_records(args, ctx)
        content = ObjectStoreContentSource(ctx.objects)
        formatter = select_formatter(args.output, content, content)
        formatter.format(records, out)
    except (
        ArgParseError,
        RevisionResolveError,
        InvalidOidError,
        ObjectNotFoundError,
        AmbiguousOidError,
        ObjectCorruptError,
        RefCorruptError,
        MissingObjectError,
        PathConflictError,
        OSError,
    ) as e:
        print(f"diff-tree: {e}", file=err)
        return 128

    return compute_exit_code(args.output, records)
