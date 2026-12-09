from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TextIO

from commands.update_index import UpdateIndexArgs, run_update_index
from errors.errors import ArgParseError, IndexCorruptError
from index.index import Index
from index.index_manager import IndexManager
from vcs.add_context import AddContext
from vcs.cli_paths import normalize_relative_path
from worktree.walker import LocalWorkTreeWalker, WalkEntry


_FORBIDDEN = frozenset({
    "-i", "--interactive",
    "-p", "--patch",
    "-e", "--edit",
    "-U", "--unified",
    "--inter-hunk-context",
    "--sparse",
    "--renormalize",
    "--resolved",
    "--no-warn-embedded-repo",
    "--ignore-errors",
    "-f", "--force",
})

_DEFERRED = frozenset({
    "-n", "--dry-run",
    "-N", "--intent-to-add",
    "--pathspec-file-nul",
})


@dataclass
class AddArgs:
    all:       bool = False
    no_all:    bool = False
    update:    bool = False
    verbose:   bool = False
    refresh:   bool = False
    chmod:     bool | None = None
    pathspecs: list[str] = field(default_factory=list)

    def validate(self) -> str | None:
        modes = [("--all", self.all), ("--no-all", self.no_all), ("-u", self.update)]
        active = [n for n, on in modes if on]
        if len(active) > 1:
            return f"cannot combine {' with '.join(active)}"
        if self.refresh and (self.all or self.no_all or self.update):
            return "--refresh cannot be combined with --all/--no-all/-u"
        if self.refresh and self.chmod is not None:
            return "--refresh cannot be combined with --chmod"
        if not (self.pathspecs or self.all or self.no_all or self.update or self.refresh):
            return "nothing specified, nothing added"
        return None
        return None


def parse_add(argv: list[str]) -> AddArgs:
    args = AddArgs()
    seen_dashdash = False

    for token in argv:
        if seen_dashdash:
            args.pathspecs.append(_normalize_pathspec(token))
            continue
        if token == "--":
            seen_dashdash = True
            continue
        if token in _FORBIDDEN:
            raise ArgParseError(f"add: unsupported flag: {token}")
        if token in _DEFERRED:
            raise ArgParseError(f"add: not implemented: {token}")
        if token.startswith("--pathspec-from-file"):
            raise ArgParseError(f"add: not implemented: --pathspec-from-file")
        if token in ("-A", "--all", "--no-ignore-removal"):
            args.all = True
            continue
        if token in ("--no-all", "--ignore-removal"):
            args.no_all = True
            continue
        if token in ("-u", "--update"):
            args.update = True
            continue
        if token in ("-v", "--verbose"):
            args.verbose = True
            continue
        if token == "--refresh":
            args.refresh = True
            continue
        if token == "--chmod=+x":
            args.chmod = True
            continue
        if token == "--chmod=-x":
            args.chmod = False
            continue
        if token.startswith("--chmod="):
            raise ArgParseError(f"add: bad --chmod value: {token}")
        if token.startswith("-") and token != "-":
            raise ArgParseError(f"add: unknown flag: {token}")
        args.pathspecs.append(_normalize_pathspec(token))

    return args


def _normalize_pathspec(raw: str) -> str:
    if any(c in raw for c in "*?["):
        raise ArgParseError(f"add: glob patterns not supported: {raw!r}")
    if raw in (".", "./"):
        return "."
    return normalize_relative_path(raw)


# ---- run -------------------------------------------------------------------

def run_add(
    args: AddArgs,
    ctx: AddContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"add: {error}", file=err)
        return 1
    if args.refresh:
        return _run_refresh(args, ctx, stdin, out, err)
    return _run_files(args, ctx, stdin, out, err)


def _run_refresh(args, ctx, stdin, out, err) -> int:
    if not args.pathspecs:
        return run_update_index(
            UpdateIndexArgs(refresh=True),
            ctx.update_index, stdin, out, err,
        )
    walker = LocalWorkTreeWalker(ctx.root)
    expanded = _expand_specs(args.pathspecs, walker, idx=None, remove_enabled=False, err=err)
    if not expanded:
        return 0
    return run_update_index(
        UpdateIndexArgs(refresh=True, paths=expanded),
        ctx.update_index, stdin, out, err,
    )


def _run_files(args, ctx, stdin, out, err) -> int:
    walker = LocalWorkTreeWalker(ctx.root)
    remove_enabled = args.all or args.update

    idx: Index | None = None
    if remove_enabled:
        try:
            idx = IndexManager(ctx.update_index.index).load()
        except IndexCorruptError as e:
            print(f"add: {e}", file=err)
            return 1

    if args.pathspecs:
        expanded = _expand_specs(args.pathspecs, walker, idx, remove_enabled, err)
    elif args.all:
        assert idx is not None
        walk_files = _walk_files(walker.iter_files(""), err)
        expanded = sorted(set(walk_files + [e.path for e in idx.entries()]))
    elif args.update:
        assert idx is not None
        expanded = [e.path for e in idx.entries()]
    else:
        # --no-all (or --ignore-removal): walk tree, no idx union.
        expanded = _walk_files(walker.iter_files(""), err)

    if not expanded:
        return 0

    return run_update_index(
        UpdateIndexArgs(
            add=not args.update,
            remove=remove_enabled,
            verbose=args.verbose,
            chmod=args.chmod,
            paths=expanded,
        ),
        ctx.update_index, stdin, out, err,
    )


def _expand_specs(
    pathspecs: list[str],
    walker: LocalWorkTreeWalker,
    idx: Index | None,
    remove_enabled: bool,
    err: TextIO,
) -> list[str]:
    out: list[str] = []
    for spec in pathspecs:
        if walker.is_directory(spec):
            out.extend(_walk_files(walker.iter_files(spec), err))
            if remove_enabled:
                assert idx is not None
                out.extend(_tracked_under(spec, idx))
            continue
        # file, symlink, or missing
        entries = list(walker.iter_files(spec))
        if entries:
            out.extend(_walk_files(iter(entries), err))
        else:
            # missing: pass through raw so tracked-deleted entries still
            # reach --remove; no-op for untracked.
            out.append(spec)
    return sorted(set(out))


def _tracked_under(spec: str, idx: Index) -> list[str]:
    if spec in (".", "./"):
        return [e.path for e in idx.entries()]
    prefix = spec.rstrip("/") + "/"
    return [
        e.path for e in idx.entries()
        if e.path.startswith(prefix) or e.path == spec
    ]


def _walk_files(entries: Iterator[WalkEntry], err: TextIO) -> list[str]:
    files: list[str] = []
    for entry in entries:
        if entry.kind == "file":
            files.append(entry.path)
            continue
        print(
            f"add: cannot add {entry.path!r}: unsupported mode 0o120000",
            file=err,
        )
    return files


