# commands/diff_files.py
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
    snapshot_from_worktree,
)
from errors.errors import (
    ArgParseError,
    IndexCorruptError,
    ObjectCorruptError,
    ObjectNotFoundError,
)
from index.index_manager import IndexManager
from vcs.diff_files_context import DiffFilesContext


# ---- args ------------------------------------------------------------------

@dataclass
class DiffFilesArgs:
    output: DiffOutputOptions = field(default_factory=DiffOutputOptions)
    pathspecs: list[str] = field(default_factory=list)


# ---- parser ----------------------------------------------------------------

def parse_diff_files(argv: list[str]) -> DiffFilesArgs:
    args = DiffFilesArgs()
    seen_dashdash = False
    i = 0

    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            args.pathspecs.append(normalize_diff_pathspec(token, "diff-files"))
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        next_i = try_parse_output_flag(argv, i, args.output, "diff-files")
        if next_i is not None:
            i = next_i
            continue

        if token.startswith("-"):
            raise ArgParseError(f"diff-files: unknown flag: {token}")

        args.pathspecs.append(normalize_diff_pathspec(token, "diff-files"))
        i += 1

    return args


# ---- run -------------------------------------------------------------------

def run_diff_files(
    args: DiffFilesArgs,
    ctx: DiffFilesContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        idx = IndexManager(ctx.index).load()
    except IndexCorruptError as e:
        print(f"diff-files: {e}", file=err)
        return 128

    try:
        left = snapshot_from_index(idx)
        candidate_paths = [
            p for p in left if matches_pathspecs(p, args.pathspecs)
        ]
        right = snapshot_from_worktree(candidate_paths, ctx.worktree)
        records = diff_snapshots(left, right, args.pathspecs)

        formatter = select_formatter(
            args.output,
            ObjectStoreContentSource(ctx.objects),
            WorkTreeContentSource(ctx.worktree),
        )
        formatter.format(records, out)
    except (ObjectNotFoundError, ObjectCorruptError, OSError) as e:
        print(f"diff-files: {e}", file=err)
        return 128

    return compute_exit_code(args.output, records)
