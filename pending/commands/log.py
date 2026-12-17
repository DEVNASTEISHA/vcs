# commands/log.py
from __future__ import annotations

from dataclasses import dataclass
import datetime
import io
from typing import Protocol, TextIO

from commands.diff_tree import DiffTreeArgs, run_diff_tree
from commands.rev_list import RevListArgs, run_rev_list
from diff.cli import DiffOutputOptions
from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    InvalidOidError,
    ObjectCorruptError,
    ObjectNotFoundError,
    RefCorruptError,
    RevisionResolveError,
)
from object.commit_reader import ParsedCommit
from vcs.log_context import LogContext


_FORBIDDEN = frozenset({
    "--graph",
    "--decorate",
    "--all",
    "--branches",
    "--tags",
    "--merges",
    "--no-merges",
    "--first-parent",
    "--topo-order",
    "--date-order",
    "--author-date-order",
    "--stat",
    "--numstat",
    "--shortstat",
})

_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = (
    "",
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


# ---- args ------------------------------------------------------------------

@dataclass
class LogArgs:
    revision: str = "HEAD"
    max_count: int | None = None
    skip: int = 0
    reverse: bool = False
    oneline: bool = False
    patch: bool = False
    unified: int = 3

    def validate(self) -> str | None:
        if not self.revision:
            return "empty revision"
        if self.max_count is not None and self.max_count < 0:
            return f"max-count must be >= 0, got {self.max_count}"
        if self.skip < 0:
            return f"skip must be >= 0, got {self.skip}"
        if self.unified < 0:
            return f"unified context must be >= 0, got {self.unified}"
        return None


# ---- parser ----------------------------------------------------------------

def parse_log(argv: list[str]) -> LogArgs:
    args = LogArgs()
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

        if token in _FORBIDDEN:
            raise ArgParseError(f"log: unsupported flag: {token}")

        if token == "--reverse":
            args.reverse = True
            i += 1
            continue

        if token == "--oneline":
            args.oneline = True
            i += 1
            continue

        if token in ("-p", "-u", "--patch"):
            args.patch = True
            i += 1
            continue

        if token in ("-n", "--max-count"):
            if i + 1 >= len(argv):
                raise ArgParseError(f"log: missing value for {token}")
            args.max_count = _parse_non_neg_int(token, argv[i + 1])
            i += 2
            continue

        if token.startswith("--max-count="):
            args.max_count = _parse_non_neg_int(
                "--max-count", token[len("--max-count=") :]
            )
            i += 1
            continue

        if token.startswith("-n") and len(token) > 2:
            args.max_count = _parse_non_neg_int("-n", token[2:])
            i += 1
            continue

        if token == "--skip":
            if i + 1 >= len(argv):
                raise ArgParseError("log: missing value for --skip")
            args.skip = _parse_non_neg_int("--skip", argv[i + 1])
            i += 2
            continue

        if token.startswith("--skip="):
            args.skip = _parse_non_neg_int("--skip", token[len("--skip=") :])
            i += 1
            continue

        if token in ("-U", "--unified"):
            if i + 1 >= len(argv):
                raise ArgParseError(f"log: missing value for {token}")
            args.unified = _parse_non_neg_int(token, argv[i + 1])
            i += 2
            continue

        if token.startswith("--unified="):
            args.unified = _parse_non_neg_int(
                "--unified", token[len("--unified=") :]
            )
            i += 1
            continue

        if token.startswith("-U") and len(token) > 2:
            args.unified = _parse_non_neg_int("-U", token[2:])
            i += 1
            continue

        if token.startswith("-") and len(token) > 1 and token[1:].isdigit():
            args.max_count = _parse_non_neg_int(token, token[1:])
            i += 1
            continue

        if token.startswith("-"):
            raise ArgParseError(f"log: unknown flag: {token}")

        positionals.append(token)
        i += 1

    if len(positionals) > 1:
        raise ArgParseError("log: expected at most one <revision>")
    if len(positionals) == 1:
        args.revision = positionals[0]

    return args


def _parse_non_neg_int(flag: str, raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise ArgParseError(f"log: {flag} expects an integer, got {raw!r}") from None
    if value < 0:
        raise ArgParseError(f"log: {flag} must be >= 0, got {value}")
    return value


# ---- formatters (OCP) ------------------------------------------------------

class LogEntryFormatter(Protocol):
    def format(self, commit: ParsedCommit, out: TextIO) -> None: ...


class MediumLogFormatter:
    def format(self, commit: ParsedCommit, out: TextIO) -> None:
        out.write(f"commit {commit.oid}\n")
        out.write(f"Author: {commit.author.name} <{commit.author.email}>\n")
        out.write(
            f"Date:   {_format_date(commit.author.timestamp, commit.author.tz_offset)}\n"
        )
        out.write("\n")
        text = commit.message.decode("utf-8", errors="replace").rstrip("\n")
        if text:
            for line in text.split("\n"):
                out.write(f"    {line}\n" if line else "\n")


class OnelineLogFormatter:
    def format(self, commit: ParsedCommit, out: TextIO) -> None:
        text = commit.message.decode("utf-8", errors="replace")
        lines = text.splitlines()
        subject = lines[0] if lines else ""
        out.write(f"{commit.oid[:7]} {subject}\n")


def _select_formatter(args: LogArgs) -> LogEntryFormatter:
    if args.oneline:
        return OnelineLogFormatter()
    return MediumLogFormatter()


def _format_date(timestamp: str, tz_offset: str) -> str:
    ts = int(timestamp)
    sign = 1 if tz_offset.startswith("+") else -1
    hours = int(tz_offset[1:3])
    minutes = int(tz_offset[3:5])
    tz = datetime.timezone(datetime.timedelta(minutes=sign * (hours * 60 + minutes)))
    dt = datetime.datetime.fromtimestamp(ts, tz=tz)
    day = _DAYS[dt.weekday()]
    month = _MONTHS[dt.month]
    return (
        f"{day} {month} {dt.day:2d} "
        f"{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d} {dt.year} {tz_offset}"
    )


# ---- run -------------------------------------------------------------------

def _resolve_start(rev: str, ctx: LogContext, err: TextIO) -> str | None:
    try:
        ref_oid = ctx.rev_list.refs.resolve(rev)
    except ArgParseError:
        pass
    except RefCorruptError as e:
        print(f"log: {e}", file=err)
        return None
    else:
        if ref_oid is None:
            print(f"log: your current branch does not have any commits yet", file=err)
            return None
        return ref_oid

    try:
        return ctx.resolver.resolve(rev)
    except (
        ArgParseError,
        RevisionResolveError,
        InvalidOidError,
        ObjectNotFoundError,
        AmbiguousOidError,
        ObjectCorruptError,
        RefCorruptError,
    ) as e:
        print(f"log: {e}", file=err)
        return None


def run_log(
    args: LogArgs,
    ctx: LogContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"log: {error}", file=err)
        return 1

    start_oid = _resolve_start(args.revision, ctx, err)
    if start_oid is None:
        return 1

    rev_buf = io.StringIO()
    rev_code = run_rev_list(
        RevListArgs(
            commit=start_oid,
            max_count=args.max_count,
            skip=args.skip,
            reverse=args.reverse,
        ),
        ctx.rev_list,
        stdin,
        rev_buf,
        err,
    )
    if rev_code != 0:
        return rev_code

    oids = rev_buf.getvalue().splitlines()
    formatter = _select_formatter(args)

    for idx, oid in enumerate(oids):
        try:
            commit = ctx.commits.read_commit(oid)
        except (ObjectNotFoundError, ObjectCorruptError) as e:
            print(f"log: {e}", file=err)
            return 1

        if idx > 0 and (not args.oneline or args.patch):
            out.write("\n")

        formatter.format(commit, out)

        if args.patch:
            patch_buf = io.StringIO()
            diff_code = run_diff_tree(
                DiffTreeArgs(
                    rev_a=oid,
                    recursive=True,
                    root=True,
                    output=DiffOutputOptions(
                        format_mode="patch",
                        unified=args.unified,
                    ),
                ),
                ctx.diff_tree,
                stdin,
                patch_buf,
                err,
            )
            if diff_code != 0:
                return diff_code
            patch_text = patch_buf.getvalue()
            if patch_text:
                out.write("\n")
                out.write(patch_text)

    return 0
