from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

from commands.checkout_index import CheckoutIndexArgs, run_checkout_index
from commands.read_tree import ReadTreeArgs, run_read_tree
from commands.update_ref import UpdateRefArgs, run_update_ref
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
    RevisionSyntaxError,
)
from index.index_entry import IndexEntry
from index.index_manager import IndexManager
from index.tree_flattener import TreeFlattener
from object.objects import read_object
from refs.guard import RequireAbsent, RequireOid
from vcs.checkout_index_context import CheckoutIndexContext
from vcs.cli_paths import normalize_relative_path
from vcs.read_tree_context import ReadTreeContext
from vcs.reset_context import ResetContext


_MODES = {"--soft": "soft", "--mixed": "mixed", "--hard": "hard"}
_REJECTED_FLAGS = frozenset({
    "--merge", "--keep",
    "-p", "--patch",
    "--recurse-submodules", "--no-recurse-submodules",
    "-N", "--intent-to-add",
    "--pathspec-file-nul", "-z",
    "--refresh", "--no-refresh",
})
_REJECTED_PREFIXES = ("-U", "--unified", "--inter-hunk-context")


@dataclass
class ResetArgs:
    mode:               str = "mixed"
    explicit_mode:      bool = False
    commit:             str | None = None
    pathspecs:          list[str] = field(default_factory=list)
    quiet:              bool = False
    pathspec_from_file: str | None = None
    path_mode:          bool = False

    def validate(self) -> str | None:
        if self.explicit_mode and self.path_mode:
            return f"--{self.mode} cannot be combined with a pathspec"
        if self.pathspec_from_file and self.pathspecs:
            return "--pathspec-from-file cannot be combined with positional pathspecs"
        if self.path_mode and not (self.pathspecs or self.pathspec_from_file):
            return "pathspec mode requires at least one path"
        return None


def parse_reset(argv: list[str]) -> ResetArgs:
    args = ResetArgs()
    seen_dashdash = False
    i = 0
    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            args.pathspecs.append(normalize_relative_path(token))
            args.path_mode = True
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token in _MODES:
            new_mode = _MODES[token]
            if args.explicit_mode and args.mode != new_mode:
                raise ArgParseError(
                    f"reset: --{args.mode} and {token} are mutually exclusive"
                )
            args.mode = new_mode
            args.explicit_mode = True
            i += 1
            continue

        if token in ("-q", "--quiet"):
            args.quiet = True
            i += 1
            continue

        if token == "--pathspec-from-file":
            if i + 1 >= len(argv):
                raise ArgParseError("reset: --pathspec-from-file requires a value")
            args.pathspec_from_file = argv[i + 1]
            args.path_mode = True
            i += 2
            continue
        if token.startswith("--pathspec-from-file="):
            args.pathspec_from_file = token[len("--pathspec-from-file="):]
            args.path_mode = True
            i += 1
            continue

        if token in _REJECTED_FLAGS or any(token.startswith(p) for p in _REJECTED_PREFIXES):
            raise ArgParseError(f"reset: unsupported flag: {token}")
        if token.startswith("-"):
            raise ArgParseError(f"reset: unknown flag: {token}")

        if args.commit is not None:
            raise ArgParseError(f"reset: unexpected positional: {token!r}")
        args.commit = token
        i += 1

    return args


def run_reset(
    args: ResetArgs,
    ctx: ResetContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"reset: {error}", file=err)
        return 1
    if args.path_mode:
        return _run_paths(args, ctx, err)
    return _run_commit(args, ctx, err)


# ---- path mode -------------------------------------------------------------

def _matches(path: str, pathspecs: list[str]) -> bool:
    for spec in pathspecs:
        if path == spec or path.startswith(spec + "/"):
            return True
    return False


def _read_pathspecs_from_file(path: str, err: TextIO) -> list[str] | None:
    try:
        raw = Path(path).read_text()
    except OSError as e:
        print(f"reset: {e}", file=err)
        return None
    specs: list[str] = []
    for line in raw.split("\n"):
        if not line:
            continue
        try:
            specs.append(normalize_relative_path(line))
        except ArgParseError as e:
            print(f"reset: {e}", file=err)
            return None
    return specs


def _run_paths(args: ResetArgs, ctx: ResetContext, err: TextIO) -> int:
    target_rev = args.commit or "HEAD"

    try:
        oid = ctx.resolver.resolve(target_rev)
        obj = read_object(oid, ctx.objects)
        if obj.type == "tree":
            tree_oid = oid
        elif obj.type == "commit":
            tree_oid = ctx.commits.read_commit(oid).tree
        else:
            print(f"reset: {oid} is a {obj.type}, not a commit or tree", file=err)
            return 1
        tree_obj = read_object(tree_oid, ctx.objects)
        target_entries = {
            e.path: e for e in TreeFlattener(ctx.objects).flatten(tree_obj)
        }
    except (
        RevisionSyntaxError, RevisionResolveError,
        InvalidOidError, ObjectNotFoundError, AmbiguousOidError,
        ObjectCorruptError, MissingObjectError, PathConflictError,
    ) as e:
        print(f"reset: {e}", file=err)
        return 1

    try:
        old_idx = IndexManager(ctx.index).load()
    except IndexCorruptError as e:
        print(f"reset: {e}", file=err)
        return 1

    if args.pathspec_from_file:
        pathspecs = _read_pathspecs_from_file(args.pathspec_from_file, err)
        if pathspecs is None:
            return 1
    else:
        pathspecs = list(args.pathspecs)

    if not pathspecs:
        print("reset: no pathspec was given", file=err)
        return 1

    for path, entry in target_entries.items():
        if _matches(path, pathspecs):
            old_idx.add(entry)

    for entry in old_idx.entries():
        if _matches(entry.path, pathspecs) and entry.path not in target_entries:
            old_idx.remove(entry.path)

    try:
        IndexManager(ctx.index).save(old_idx)
    except OSError as e:
        print(f"reset: {e}", file=err)
        return 1
    return 0


# ---- commit mode -----------------------------------------------------------

def _run_commit(args: ResetArgs, ctx: ResetContext, err: TextIO) -> int:
    try:
        current = ctx.refs.resolve("HEAD")
    except RefCorruptError as e:
        print(f"reset: {e}", file=err)
        return 1

    target_rev = args.commit or "HEAD"

    try:
        target_oid = ctx.resolver.resolve(target_rev)
        target_obj = read_object(target_oid, ctx.objects)
        if target_obj.type != "commit":
            print(
                f"reset: {target_oid} is a {target_obj.type}, not a commit",
                file=err,
            )
            return 1
        target_tree_oid = ctx.commits.read_commit(target_oid).tree
    except (
        RevisionSyntaxError, RevisionResolveError,
        InvalidOidError, ObjectNotFoundError, AmbiguousOidError,
        ObjectCorruptError,
    ) as e:
        print(f"reset: {e}", file=err)
        return 1

    old_idx = None
    target_entries: dict[str, IndexEntry] = {}
    if args.mode == "hard":
        try:
            old_idx = IndexManager(ctx.index).load()
            tree_obj = read_object(target_tree_oid, ctx.objects)
            target_entries = {
                e.path: e for e in TreeFlattener(ctx.objects).flatten(tree_obj)
            }
        except (
            IndexCorruptError, ObjectNotFoundError,
            ObjectCorruptError, MissingObjectError, PathConflictError,
        ) as e:
            print(f"reset: {e}", file=err)
            return 1

    guard = RequireAbsent() if current is None else RequireOid(current)
    ref_code = run_update_ref(
        UpdateRefArgs(ref="HEAD", new_oid=target_oid, guard=guard),
        ctx.refs_writer, io.StringIO(""), io.StringIO(""), err,
    )
    if ref_code != 0:
        return ref_code

    if args.mode == "soft":
        return 0

    read_ctx = ReadTreeContext(index=ctx.index, objects=ctx.objects)
    rt_code = run_read_tree(
        ReadTreeArgs(tree=target_tree_oid),
        read_ctx, io.StringIO(""), io.StringIO(""), err,
    )
    if rt_code != 0:
        return rt_code

    if args.mode == "mixed":
        return 0

    checkout_ctx = CheckoutIndexContext(
        index=ctx.index, objects=ctx.objects, writer=ctx.writer,
    )
    co_code = run_checkout_index(
        CheckoutIndexArgs(all=True, force=True, quiet=True),
        checkout_ctx, io.StringIO(""), io.StringIO(""), err,
    )
    if co_code != 0:
        return co_code

    assert old_idx is not None
    for entry in old_idx.entries():
        if entry.path in target_entries:
            continue
        try:
            ctx.writer.remove(entry.path)
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"reset: {e}", file=err)
            return 1
    return 0

