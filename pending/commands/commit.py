from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from errors.errors import (
    ArgParseError,
    EmptyCommitMessageError,
    IndexCorruptError,
    InvalidCommitSignatureError,
    MissingObjectError,
    NothingToCommitError,
    ObjectCorruptError,
    ObjectNotFoundError,
    PathConflictError,
    RefCorruptError,
    RefGuardMismatchError,
)
from index.index import Index
from index.index_entry import IndexEntry
from index.index_manager import IndexManager
from index.tree_builder import TreeBuilder
from index.tree_flattener import TreeFlattener
from object.commit_writer import hash_and_store_commit
from object.objects import read_object
from refs.guard import RequireAbsent, RequireOid
from vcs.commit_context import CommitContext
from vcs.pathspec import matches_path, normalize_pathspec, read_pathspecs_from_file
from worktree.walker import LocalWorkTreeWalker


_EMPTY_TREE_OID = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
_REGULAR_MODE = 0o100644
_EXEC_MODE    = 0o100755
_ANY_EXEC     = 0o111


@dataclass
class CommitArgs:
    messages:            list[str] = field(default_factory=list)
    quiet:               bool = False
    allow_empty:         bool = False
    allow_empty_message: bool = False
    pathspecs:           list[str] = field(default_factory=list)
    pathspec_from_file:  str | None = None
    only:                bool = False
    pathspec_mode:       bool = False

    def validate(self) -> str | None:
        if self.only and not self.pathspec_mode:
            return "-o/--only requires a pathspec"
        if self.pathspec_from_file and self.pathspecs:
            return "--pathspec-from-file cannot be combined with positional pathspecs"
        if self.pathspec_from_file == "-" and not self.messages:
            return "--pathspec-from-file=- requires -m (stdin used for pathspecs)"
        return None


def parse_commit(argv: list[str]) -> CommitArgs:
    args = CommitArgs()
    seen_dashdash = False
    i = 0
    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            args.pathspecs.append(normalize_pathspec(token, "commit"))
            args.pathspec_mode = True
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token in ("-m", "--message"):
            if i + 1 >= len(argv):
                raise ArgParseError(f"commit: {token} requires a value")
            args.messages.append(argv[i + 1])
            i += 2
            continue
        if token.startswith("--message="):
            args.messages.append(token[len("--message="):])
            i += 1
            continue
        if token.startswith("-m") and len(token) > 2:
            args.messages.append(token[2:])
            i += 1
            continue

        if token in ("-q", "--quiet"):
            args.quiet = True
            i += 1
            continue
        if token == "--allow-empty":
            args.allow_empty = True
            i += 1
            continue
        if token == "--allow-empty-message":
            args.allow_empty_message = True
            i += 1
            continue

        if token in ("-o", "--only"):
            args.only = True
            i += 1
            continue

        if token == "--pathspec-from-file":
            if i + 1 >= len(argv):
                raise ArgParseError("commit: --pathspec-from-file requires a value")
            args.pathspec_from_file = argv[i + 1]
            args.pathspec_mode = True
            i += 2
            continue
        if token.startswith("--pathspec-from-file="):
            args.pathspec_from_file = token[len("--pathspec-from-file="):]
            args.pathspec_mode = True
            i += 1
            continue

        if token == "--pathspec-file-nul":
            raise ArgParseError("commit: --pathspec-file-nul is not supported")
        if token.startswith("-"):
            raise ArgParseError(f"commit: unknown flag: {token}")

        args.pathspecs.append(normalize_pathspec(token, "commit"))
        args.pathspec_mode = True
        i += 1

    return args


def _cleanup_strip(text: str) -> str:
    lines = [line.rstrip() for line in text.split("\n")]
    lines = [line for line in lines if not line.startswith("#")]
    collapsed: list[str] = []
    prev_blank = False
    for line in lines:
        is_blank = (line == "")
        if is_blank and prev_blank:
            continue
        collapsed.append(line)
        prev_blank = is_blank
    while collapsed and collapsed[0] == "":
        collapsed.pop(0)
    while collapsed and collapsed[-1] == "":
        collapsed.pop()
    if not collapsed:
        return ""
    return "\n".join(collapsed) + "\n"


def _read_stdin_text(stdin: TextIO) -> str:
    buf = getattr(stdin, "buffer", None)
    if buf is not None:
        return buf.read().decode("utf-8", errors="surrogateescape")
    return stdin.read()


def _compose_message(args: CommitArgs, stdin: TextIO) -> bytes:
    if args.messages:
        text = "\n\n".join(args.messages)
    else:
        text = _read_stdin_text(stdin)
    return _cleanup_strip(text).encode("utf-8", errors="surrogateescape")


def _build_index_tree(ctx: CommitContext, err: TextIO) -> str | None:
    try:
        idx = IndexManager(ctx.update_index.index).load()
    except IndexCorruptError as e:
        print(f"commit: {e}", file=err)
        return None
    try:
        return TreeBuilder(ctx.objects).build(idx)
    except (MissingObjectError, PathConflictError) as e:
        print(f"commit: {e}", file=err)
        return None


def _read_head_entries(
    head_oid: str | None, ctx: CommitContext, err: TextIO,
) -> dict[str, IndexEntry] | None:
    if head_oid is None:
        return {}
    try:
        head_tree_oid = ctx.commits.read_commit(head_oid).tree
        head_tree_obj = read_object(head_tree_oid, ctx.objects)
        return {
            e.path: e
            for e in TreeFlattener(ctx.objects).flatten(head_tree_obj)
        }
    except (
        ObjectNotFoundError, ObjectCorruptError,
        MissingObjectError, PathConflictError,
    ) as e:
        print(f"commit: {e}", file=err)
        return None


def _build_pathspec_tree(
    args: CommitArgs,
    ctx: CommitContext,
    head_oid: str | None,
    err: TextIO,
) -> tuple[str, dict[str, IndexEntry], dict[str, IndexEntry]] | None:
    """Returns (tree_oid, matched_wt, head_entries), or None on error."""
    head_entries = _read_head_entries(head_oid, ctx, err)
    if head_entries is None:
        return None

    walker = LocalWorkTreeWalker(ctx.root)
    reader = ctx.update_index.worktree
    blobs  = ctx.update_index.blobs

    matched_wt: dict[str, IndexEntry] = {}
    any_wt_match = False

    for spec in args.pathspecs:
        for we in walker.iter_files(spec):
            any_wt_match = True
            if we.kind != "file":
                print(
                    f"commit: cannot commit {we.path!r}: unsupported mode 0o120000",
                    file=err,
                )
                continue
            try:
                data = reader.read(we.path)
                oid  = blobs.write_blob(data)
                stat = reader.stat(we.path)
            except OSError as e:
                print(f"commit: {e}", file=err)
                return None
            mode = _EXEC_MODE if stat.mode & _ANY_EXEC else _REGULAR_MODE
            matched_wt[we.path] = IndexEntry(
                path=we.path, oid=oid, mode=mode, stat=stat,
            )

    any_head_match = any(matches_path(p, args.pathspecs) for p in head_entries)
    if not (any_wt_match or any_head_match):
        print(
            "commit: pathspec did not match any file(s) known to git",
            file=err,
        )
        return None

    result = dict(head_entries)
    result.update(matched_wt)
    for p in list(result):
        if matches_path(p, args.pathspecs) and p not in matched_wt:
            del result[p]

    try:
        tree_oid = TreeBuilder(ctx.objects).build(Index(result.values()))
    except (MissingObjectError, PathConflictError) as e:
        print(f"commit: {e}", file=err)
        return None

    return tree_oid, matched_wt, head_entries


def _stage_matched_paths(
    ctx: CommitContext,
    pathspecs: list[str],
    matched_wt: dict[str, IndexEntry],
    head_entries: dict[str, IndexEntry],
    err: TextIO,
) -> None:
    try:
        idx = IndexManager(ctx.update_index.index).load()
    except IndexCorruptError as e:
        print(f"commit: staging warning: {e}", file=err)
        return
    for entry in matched_wt.values():
        idx.add(entry)
    for p in head_entries:
        if matches_path(p, pathspecs) and p not in matched_wt:
            idx.remove(p)
    try:
        IndexManager(ctx.update_index.index).save(idx)
    except OSError as e:
        print(f"commit: staging warning: {e}", file=err)


def run_commit(
    args: CommitArgs,
    ctx: CommitContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"commit: {error}", file=err)
        return 1

    if args.pathspec_from_file:
        stdin_for_paths = stdin if args.pathspec_from_file == "-" else None
        try:
            args.pathspecs = read_pathspecs_from_file(
                args.pathspec_from_file, "commit", stdin_for_paths,
            )
        except (OSError, ArgParseError) as e:
            print(f"commit: {e}", file=err)
            return 1
        if not args.pathspecs:
            print("commit: no pathspec was given", file=err)
            return 1

    try:
        head_oid = ctx.refs.resolve("HEAD")
    except RefCorruptError as e:
        print(f"commit: {e}", file=err)
        return 1

    matched_entries: dict[str, IndexEntry] | None = None
    head_entries:    dict[str, IndexEntry] | None = None

    if args.pathspec_mode:
        result = _build_pathspec_tree(args, ctx, head_oid, err)
        if result is None:
            return 1
        current_tree, matched_entries, head_entries = result
    else:
        current_tree = _build_index_tree(ctx, err)
        if current_tree is None:
            return 1

    if head_oid is None:
        head_tree = _EMPTY_TREE_OID
    else:
        try:
            head_tree = ctx.commits.read_commit(head_oid).tree
        except (ObjectNotFoundError, ObjectCorruptError) as e:
            print(f"commit: {e}", file=err)
            return 1

    if not args.allow_empty and current_tree == head_tree:
        print(f"commit: {NothingToCommitError()}", file=err)
        return 1

    message = _compose_message(args, stdin)
    if not args.allow_empty_message and not message:
        print(f"commit: {EmptyCommitMessageError()}", file=err)
        return 1

    parents = [] if head_oid is None else [head_oid]

    try:
        new_oid = hash_and_store_commit(current_tree, parents, message, ctx.objects)
    except InvalidCommitSignatureError as e:
        print(f"commit: {e}", file=err)
        return 1

    guard = RequireAbsent() if head_oid is None else RequireOid(head_oid)
    try:
        ctx.refs_writer.update("HEAD", new_oid, guard)
    except (RefGuardMismatchError, RefCorruptError, OSError) as e:
        print(f"commit: {e}", file=err)
        return 1

    if not args.quiet:
        print(new_oid, file=out)

    if args.pathspec_mode:
        assert matched_entries is not None and head_entries is not None
        _stage_matched_paths(
            ctx, args.pathspecs, matched_entries, head_entries, err,
        )

    return 0

