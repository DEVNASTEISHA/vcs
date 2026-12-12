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
from index.index_manager import IndexManager
from index.tree_builder import TreeBuilder
from object.commit_writer import hash_and_store_commit
from refs.guard import RequireAbsent, RequireOid
from vcs.commit_context import CommitContext


_EMPTY_TREE_OID = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


@dataclass
class CommitArgs:
    messages:            list[str] = field(default_factory=list)
    quiet:               bool = False
    allow_empty:         bool = False
    allow_empty_message: bool = False


def parse_commit(argv: list[str]) -> CommitArgs:
    args = CommitArgs()
    seen_dashdash = False
    i = 0
    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            raise ArgParseError(f"commit: positional args not supported: {token!r}")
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

        if token.startswith("-"):
            raise ArgParseError(f"commit: unknown flag: {token}")
        raise ArgParseError(f"commit: positional args not supported: {token!r}")

    return args


def _cleanup_strip(text: str) -> str:
    """Git 'strip' cleanup mode:
    - strip trailing whitespace from each line
    - remove lines beginning with '#'
    - collapse consecutive blank lines into one
    - strip leading and trailing blank lines
    Returns text with a single trailing newline, or '' if everything was removed.
    """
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
    """Read stdin as text. Real sys.stdin exposes `.buffer` (binary);
    StringIO (tests) does not. Support both."""
    buf = getattr(stdin, "buffer", None)
    if buf is not None:
        return buf.read().decode("utf-8", errors="surrogateescape")
    return stdin.read()

def _compose_message(args: CommitArgs, stdin: TextIO) -> bytes:
    if args.messages:
        text = "\n\n".join(args.messages)
    else:
        text = _read_stdin_text(stdin)
    cleaned = _cleanup_strip(text)
    return cleaned.encode("utf-8", errors="surrogateescape")


def run_commit(
    args: CommitArgs,
    ctx: CommitContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        idx = IndexManager(ctx.index).load()
    except IndexCorruptError as e:
        print(f"commit: {e}", file=err)
        return 1

    try:
        current_tree = TreeBuilder(ctx.objects).build(idx)
    except (MissingObjectError, PathConflictError) as e:
        print(f"commit: {e}", file=err)
        return 1

    try:
        head_oid = ctx.refs.resolve("HEAD")
    except RefCorruptError as e:
        print(f"commit: {e}", file=err)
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

    return 0


