# commands/status.py
from __future__ import annotations

from dataclasses import dataclass, field
import io
from typing import Protocol, TextIO

from commands.diff_files import DiffFilesArgs, run_diff_files
from commands.diff_index import DiffIndexArgs, run_diff_index
from commands.ls_files import LsFilesArgs, run_ls_files
from commands.update_index import UpdateIndexArgs, run_update_index
from diff.cli import DiffOutputOptions, normalize_diff_pathspec
from errors.errors import ArgParseError, RefCorruptError
from vcs.status_context import StatusContext


_FORBIDDEN = frozenset({
    "--ignored",
    "--ignore-submodules",
    "--ahead-behind",
    "--show-stash",
    "--renames",
    "--no-renames",
})

_STAGED_LABELS = {
    "A": "new file:",
    "M": "modified:",
    "D": "deleted:",
}

_UNSTAGED_LABELS = {
    "M": "modified:",
    "D": "deleted:",
}


# ---- args ------------------------------------------------------------------

@dataclass
class StatusArgs:
    short: bool = False
    porcelain: bool = False
    branch: bool = False
    nul: bool = False
    untracked_mode: str = "all"   # "all" | "no"
    pathspecs: list[str] = field(default_factory=list)


# ---- parser ----------------------------------------------------------------

def parse_status(argv: list[str]) -> StatusArgs:
    args = StatusArgs()
    seen_dashdash = False

    for token in argv:
        if seen_dashdash:
            args.pathspecs.append(normalize_diff_pathspec(token, "status"))
            continue

        if token == "--":
            seen_dashdash = True
            continue

        if token in _FORBIDDEN:
            raise ArgParseError(f"status: unsupported flag: {token}")

        if token in ("-s", "--short"):
            args.short = True
            continue

        if token == "--porcelain":
            args.porcelain = True
            continue

        if token in ("-b", "--branch"):
            args.branch = True
            continue

        if token == "-z":
            args.nul = True
            continue

        if token in ("-u", "--untracked-files", "-uall", "-unormal",
                     "--untracked-files=all", "--untracked-files=normal"):
            args.untracked_mode = "all"
            continue

        if token in ("-uno", "--untracked-files=no"):
            args.untracked_mode = "no"
            continue

        if token.startswith("-u") or token.startswith("--untracked-files="):
            raise ArgParseError(f"status: unsupported untracked mode: {token}")

        if token.startswith("-"):
            raise ArgParseError(f"status: unknown flag: {token}")

        args.pathspecs.append(normalize_diff_pathspec(token, "status"))

    return args


# ---- report + formatters (OCP) ---------------------------------------------

@dataclass(frozen=True)
class StatusReport:
    branch: str
    unborn: bool
    staged: dict[str, str]
    unstaged: dict[str, str]
    untracked: list[str]


class StatusFormatter(Protocol):
    def format(self, report: StatusReport, out: TextIO) -> None: ...


class ShortStatusFormatter:
    def __init__(self, show_branch: bool, terminator: str) -> None:
        self._show_branch = show_branch
        self._term = terminator

    def format(self, report: StatusReport, out: TextIO) -> None:
        if self._show_branch:
            if report.unborn:
                out.write(f"## No commits yet on {report.branch}{self._term}")
            else:
                out.write(f"## {report.branch}{self._term}")

        tracked = sorted(set(report.staged.keys()) | set(report.unstaged.keys()))
        for path in tracked:
            x = report.staged.get(path, " ")
            y = report.unstaged.get(path, " ")
            out.write(f"{x}{y} {path}{self._term}")

        for path in report.untracked:
            out.write(f"?? {path}{self._term}")


class LongStatusFormatter:
    def format(self, report: StatusReport, out: TextIO) -> None:
        out.write(f"On branch {report.branch}\n")

        if report.unborn:
            out.write("\nNo commits yet\n")

        if report.staged:
            out.write("\nChanges to be committed:\n")
            for path in sorted(report.staged):
                label = _STAGED_LABELS.get(report.staged[path], report.staged[path])
                out.write(f"\t{label:<12}{path}\n")

        if report.unstaged:
            out.write("\nChanges not staged for commit:\n")
            for path in sorted(report.unstaged):
                label = _UNSTAGED_LABELS.get(report.unstaged[path], report.unstaged[path])
                out.write(f"\t{label:<12}{path}\n")

        if report.untracked:
            out.write("\nUntracked files:\n")
            for path in report.untracked:
                out.write(f"\t{path}\n")

        if not report.staged and not report.unstaged and not report.untracked:
            out.write("\nnothing to commit, working tree clean\n")
        elif not report.staged and not report.unstaged and report.untracked:
            out.write("\nnothing added to commit but untracked files present\n")
        elif not report.staged and report.unstaged:
            out.write("\nno changes added to commit\n")


def _select_formatter(args: StatusArgs) -> StatusFormatter:
    if args.short or args.porcelain or args.nul:
        term = "\0" if args.nul else "\n"
        return ShortStatusFormatter(show_branch=args.branch, terminator=term)
    return LongStatusFormatter()


# ---- plumbing composition helpers ------------------------------------------

def _parse_nul_name_status(raw: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in raw.split("\0"):
        if not item:
            continue
        status, path = item.split("\t", 1)
        out[path] = status
    return out


def _parse_nul_paths(raw: str) -> list[str]:
    return [item for item in raw.split("\0") if item]


def _branch_name(ctx: StatusContext) -> str:
    target = ctx.head.read_target()
    prefix = "refs/heads/"
    return target[len(prefix) :] if target.startswith(prefix) else target


# ---- run -------------------------------------------------------------------

def run_status(
    args: StatusArgs,
    ctx: StatusContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    try:
        branch = _branch_name(ctx)
        head_oid = ctx.refs.resolve("HEAD")
    except RefCorruptError as e:
        print(f"status: {e}", file=err)
        return 1

    # 1. Refresh stat cache if an index file already exists
    if ctx.update_index.index.exists():
        refresh_code = run_update_index(
            UpdateIndexArgs(refresh=True),
            ctx.update_index,
            stdin,
            io.StringIO(),
            err,
        )
        if refresh_code != 0:
            return refresh_code

    unborn = head_oid is None

    # 2. Staged changes: HEAD vs. Index (or all cached entries if unborn)
    staged_buf = io.StringIO()
    if unborn:
        staged_code = run_ls_files(
            LsFilesArgs(cached=True, nul=True, pathspecs=list(args.pathspecs)),
            ctx.ls_files,
            stdin,
            staged_buf,
            err,
        )
        if staged_code != 0:
            return staged_code
        staged = {p: "A" for p in _parse_nul_paths(staged_buf.getvalue())}
    else:
        staged_code = run_diff_index(
            DiffIndexArgs(
                tree_ish="HEAD",
                cached=True,
                output=DiffOutputOptions(format_mode="name-status", nul=True),
                pathspecs=list(args.pathspecs),
            ),
            ctx.diff_index,
            stdin,
            staged_buf,
            err,
        )
        if staged_code != 0:
            return staged_code
        staged = _parse_nul_name_status(staged_buf.getvalue())

    # 3. Unstaged changes: Index vs. Worktree
    unstaged_buf = io.StringIO()
    unstaged_code = run_diff_files(
        DiffFilesArgs(
            output=DiffOutputOptions(format_mode="name-status", nul=True),
            pathspecs=list(args.pathspecs),
        ),
        ctx.diff_files,
        stdin,
        unstaged_buf,
        err,
    )
    if unstaged_code != 0:
        return unstaged_code
    unstaged = _parse_nul_name_status(unstaged_buf.getvalue())

    # 4. Untracked files
    untracked: list[str] = []
    if args.untracked_mode != "no":
        untracked_buf = io.StringIO()
        untracked_code = run_ls_files(
            LsFilesArgs(others=True, nul=True, pathspecs=list(args.pathspecs)),
            ctx.ls_files,
            stdin,
            untracked_buf,
            err,
        )
        if untracked_code != 0:
            return untracked_code
        untracked = _parse_nul_paths(untracked_buf.getvalue())

    report = StatusReport(
        branch=branch,
        unborn=unborn,
        staged=staged,
        unstaged=unstaged,
        untracked=untracked,
    )
    _select_formatter(args).format(report, out)
    return 0
