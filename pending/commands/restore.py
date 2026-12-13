from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from checkout.index_checkout import IndexCheckout
from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    IndexCorruptError,
    IndexEncodeError,
    InvalidOidError,
    MissingObjectError,
    ObjectCorruptError,
    ObjectNotFoundError,
    PathConflictError,
    RefCorruptError,
    RevisionResolveError,
    RevisionSyntaxError,
    UnsupportedModeError,
)
from index.index import Index
from index.index_manager import IndexManager
from index.tree_flattener import TreeFlattener
from object.objects import read_object
from vcs.cli_paths import normalize_relative_path
from vcs.pathspec import matches_path, read_pathspecs_from_file
from vcs.restore_context import RestoreContext


_REJECTED_FLAGS = frozenset({
    "-p", "--patch",
    "--ours", "--theirs",
    "-m", "--merge",
    "--ignore-unmerged",
    "--ignore-skip-worktree-bits",
    "--progress", "--no-progress",
    "--pathspec-file-nul", "-z",
})
_REJECTED_PREFIXES = ("-U", "--unified", "--inter-hunk-context", "--conflict")


@dataclass
class RestoreArgs:
    source:             str | None = None
    staged:             bool = False
    worktree:           bool = False
    overlay:            bool = False
    quiet:              bool = False
    pathspecs:          list[str] = field(default_factory=list)
    pathspec_from_file: str | None = None

    def validate(self) -> str | None:
        if self.staged and self.worktree and self.source is None:
            return "--source is required when both --staged and --worktree are given"
        if self.pathspec_from_file and self.pathspecs:
            return "--pathspec-from-file cannot be combined with positional pathspecs"
        if not (self.pathspecs or self.pathspec_from_file):
            return "no pathspec was given"
        return None


def parse_restore(argv: list[str]) -> RestoreArgs:
    args = RestoreArgs()
    seen_dashdash = False
    i = 0
    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            args.pathspecs.append(normalize_relative_path(token))
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token in ("-S", "--staged"):
            args.staged = True
            i += 1
            continue
        if token in ("-W", "--worktree"):
            args.worktree = True
            i += 1
            continue
        if token in ("-q", "--quiet"):
            args.quiet = True
            i += 1
            continue
        if token == "--overlay":
            args.overlay = True
            i += 1
            continue
        if token == "--no-overlay":
            args.overlay = False
            i += 1
            continue

        if token in ("-s", "--source"):
            if i + 1 >= len(argv):
                raise ArgParseError(f"restore: {token} requires a value")
            args.source = argv[i + 1]
            i += 2
            continue
        if token.startswith("--source="):
            args.source = token[len("--source="):]
            i += 1
            continue
        if token.startswith("-s") and len(token) > 2:
            args.source = token[2:]
            i += 1
            continue

        if token == "--pathspec-from-file":
            if i + 1 >= len(argv):
                raise ArgParseError("restore: --pathspec-from-file requires a value")
            args.pathspec_from_file = argv[i + 1]
            i += 2
            continue
        if token.startswith("--pathspec-from-file="):
            args.pathspec_from_file = token[len("--pathspec-from-file="):]
            i += 1
            continue

        if token in _REJECTED_FLAGS or any(token.startswith(p) for p in _REJECTED_PREFIXES):
            raise ArgParseError(f"restore: unsupported flag: {token}")
        if token.startswith("-"):
            raise ArgParseError(f"restore: unknown flag: {token}")

        args.pathspecs.append(normalize_relative_path(token))
        i += 1

    return args


def _resolve_to_tree(rev: str, ctx: RestoreContext) -> str:
    """Resolve `rev` to a tree oid (peeling commits). Raises on non-tree/commit."""
    oid = ctx.resolver.resolve(rev)
    obj = read_object(oid, ctx.objects)
    if obj.type == "tree":
        return oid
    if obj.type == "commit":
        return ctx.commits.read_commit(oid).tree
    raise RevisionResolveError(rev, f"expected tree or commit, got {obj.type}")


def _resolve_source_entries(
    source_rev: str | None,
    old_idx: Index,
    ctx: RestoreContext,
) -> dict[str, object]:
    """Return {path: IndexEntry} representing the source snapshot."""
    if source_rev is None:
        return {e.path: e for e in old_idx.entries()}
    tree_oid = _resolve_to_tree(source_rev, ctx)
    tree_obj = read_object(tree_oid, ctx.objects)
    return {e.path: e for e in TreeFlattener(ctx.objects).flatten(tree_obj)}


def run_restore(
    args: RestoreArgs,
    ctx: RestoreContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"restore: {error}", file=err)
        return 1

    if args.staged and args.worktree:
        dest = "both"
    elif args.staged:
        dest = "index"
    else:
        dest = "worktree"

    source_rev = args.source
    if source_rev is None and dest == "index":
        source_rev = "HEAD"

    try:
        old_idx = IndexManager(ctx.index).load()
    except IndexCorruptError as e:
        print(f"restore: {e}", file=err)
        return 1

    try:
        source_entries = _resolve_source_entries(source_rev, old_idx, ctx)
    except (
        RevisionSyntaxError, RevisionResolveError,
        InvalidOidError, ObjectNotFoundError, AmbiguousOidError,
        ObjectCorruptError, RefCorruptError,
        MissingObjectError, PathConflictError,
    ) as e:
        print(f"restore: {e}", file=err)
        return 1

    if args.pathspec_from_file:
        try:
            pathspecs = read_pathspecs_from_file(args.pathspec_from_file, "restore")
        except (OSError, ArgParseError) as e:
            print(f"restore: {e}", file=err)
            return 1
        if not pathspecs:
            print("restore: no pathspec was given", file=err)
            return 1
    else:
        pathspecs = list(args.pathspecs)

    matched_target = {
        p: e for p, e in source_entries.items()
        if matches_path(p, pathspecs)
    }

    remove_set: list[str] = []
    if not args.overlay:
        for entry in old_idx.entries():
            if matches_path(entry.path, pathspecs) and entry.path not in source_entries:
                remove_set.append(entry.path)

    if dest in ("index", "both"):
        for path, entry in matched_target.items():
            old_idx.add(entry)
        for path in remove_set:
            old_idx.remove(path)
        try:
            IndexManager(ctx.index).save(old_idx)
        except (IndexEncodeError, OSError) as e:
            print(f"restore: {e}", file=err)
            return 1

    if dest in ("worktree", "both"):
        checkout_idx = Index(matched_target.values())
        try:
            IndexCheckout(ctx.objects, ctx.writer).checkout(
                checkout_idx,
                list(matched_target.keys()),
                force=True,
                prefix="",
            )
        except (
            UnsupportedModeError, ObjectNotFoundError,
            ObjectCorruptError, OSError,
        ) as e:
            print(f"restore: {e}", file=err)
            return 1
        for path in remove_set:
            try:
                ctx.writer.remove(path)
            except FileNotFoundError:
                pass
            except OSError as e:
                print(f"restore: {e}", file=err)
                return 1

    return 0

