from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from checkout.index_checkout import IndexCheckout
from errors.errors import (
    ArgParseError,
    IndexCorruptError,
    ObjectCorruptError,
    ObjectNotFoundError,
    UnsupportedModeError,
)
from index.index_manager import IndexManager
from vcs.checkout_index_context import CheckoutIndexContext
from vcs.cli_paths import iter_stdin_lines, normalize_relative_path


@dataclass
class CheckoutIndexArgs:
    all:    bool = False
    force:  bool = False
    quiet:  bool = False
    stdin:  bool = False
    nul:    bool = False
    prefix: str  = ""
    paths:  list[str] = field(default_factory=list)

    def validate(self) -> str | None:
        sources = (
            (self.all,   "-a/--all"),
            (self.stdin, "--stdin"),
            (bool(self.paths), "explicit paths"),
        )
        active = [name for on, name in sources if on]
        if len(active) > 1:
            return f"cannot combine {' with '.join(active)}"
        if self.nul and not self.stdin:
            return "-z requires --stdin"
        return None


def parse_checkout_index(argv: list[str]) -> CheckoutIndexArgs:
    args = CheckoutIndexArgs()
    seen_dashdash = False

    for token in argv:
        if seen_dashdash:
            args.paths.append(normalize_relative_path(token))
            continue
        if token == "--":
            seen_dashdash = True
            continue
        if token in ("-a", "--all"):
            args.all = True
            continue
        if token in ("-f", "--force"):
            args.force = True
            continue
        if token in ("-q", "--quiet"):
            args.quiet = True
            continue
        if token == "-z":
            args.nul = True
            continue
        if token == "--stdin":
            args.stdin = True
            continue
        if token.startswith("--prefix="):
            args.prefix = token[len("--prefix="):]
            continue
        if token == "--prefix":
            raise ArgParseError(
                "checkout-index: --prefix requires a value (use --prefix=<value>)"
            )
        if token.startswith("-") and token != "-":
            raise ArgParseError(f"checkout-index: unknown flag: {token}")
        args.paths.append(normalize_relative_path(token))

    return args


def run_checkout_index(
    args: CheckoutIndexArgs,
    ctx: CheckoutIndexContext,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"checkout-index: {error}", file=err)
        return 1

    if not (args.all or args.stdin or args.paths):
        return 0

    if args.all:
        paths: list[str] | None = None
    elif args.stdin:
        paths = [normalize_relative_path(p) for p in iter_stdin_lines(stdin, args.nul)]
    else:
        paths = list(args.paths)

    try:
        idx = IndexManager(ctx.index).load()
        report = IndexCheckout(ctx.objects, ctx.writer).checkout(
            idx, paths, force=args.force, prefix=args.prefix,
        )
    except (
        IndexCorruptError,
        UnsupportedModeError,
        ObjectNotFoundError,
        ObjectCorruptError,
        OSError,
    ) as e:
        print(f"checkout-index: {e}", file=err)
        return 1

    if not args.quiet:
        for p in report.skipped_exists:
            print(
                f"checkout-index: {p!r}: already exists, skipping",
                file=err,
            )
        for p in report.skipped_not_in_index:
            print(f"checkout-index: {p!r}: not in the index", file=err)

    return 0

