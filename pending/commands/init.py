from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from errors.errors import ArgParseError, RefCorruptError
from refs.head_reader import HEADReader


_REJECTED_EXACT = frozenset({
    "--bare", "--shared",
    "-b", "--initial-branch",
})
_REJECTED_PREFIXES = (
    "--template", "--separate-git-dir",
    "--object-format", "--ref-format",
    "--initial-branch", "-b",
)


@dataclass
class InitArgs:
    directory: str | None = None
    quiet:     bool = False

    def validate(self) -> str | None:
        if self.directory is not None:
            if self.directory.startswith("/"):
                return f"absolute path not allowed: {self.directory!r}"
            if any(part == ".." for part in self.directory.split("/")):
                return f"path traversal not allowed: {self.directory!r}"
        return None


def parse_init(argv: list[str]) -> InitArgs:
    args = InitArgs()
    seen_dashdash = False
    i = 0
    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            if args.directory is not None:
                raise ArgParseError(f"init: unexpected argument: {token!r}")
            args.directory = token
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token in ("-q", "--quiet"):
            args.quiet = True
            i += 1
            continue

        if token in _REJECTED_EXACT:
            raise ArgParseError(f"init: unsupported flag: {token}")
        for prefix in _REJECTED_PREFIXES:
            if token == prefix or token.startswith(prefix + "="):
                raise ArgParseError(f"init: unsupported flag: {token}")

        if token.startswith("-") and token != "-":
            raise ArgParseError(f"init: unknown flag: {token}")

        if args.directory is not None:
            raise ArgParseError(f"init: unexpected argument: {token!r}")
        args.directory = token
        i += 1

    return args


def run_init(
    args: InitArgs,
    cwd: Path,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"init: {error}", file=err)
        return 1

    target = cwd if args.directory is None else cwd / args.directory
    vcs_dir = target / ".vcs"

    if vcs_dir.exists():
        try:
            HEADReader(vcs_dir).read_target()
        except (RefCorruptError, OSError) as e:
            print(f"init: {e}", file=err)
            return 1
        return 0

    try:
        (vcs_dir / "objects").mkdir(parents=True, exist_ok=True)
        (vcs_dir / "refs" / "heads").mkdir(parents=True, exist_ok=True)
        (vcs_dir / "HEAD").write_bytes(b"ref: refs/heads/main\n")
    except OSError as e:
        print(f"init: {e}", file=err)
        return 1
    return 0

