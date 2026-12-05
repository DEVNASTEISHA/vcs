from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from errors.errors import (
    AmbiguousOidError,
    ArgParseError,
    InvalidOidError,
    ObjectCorruptError,
    ObjectNotFoundError,
    RevisionResolveError,
    RevisionSyntaxError,
    RefCorruptError,
)
from revision.resolver import RevisionResolver


@dataclass
class RevParseArgs:
    revs:   list[str] = field(default_factory=list)
    verify: bool = False
    quiet:  bool = False

    def validate(self) -> str | None:
        if self.verify:
            if len(self.revs) != 1:
                return "--verify requires exactly one <rev>"
        else:
            if not self.revs:
                return "no <rev> given"
            if self.quiet:
                return "-q requires --verify"
        return None


def parse_rev_parse(argv: list[str]) -> RevParseArgs:
    args = RevParseArgs()
    seen_dashdash = False
    for token in argv:
        if seen_dashdash:
            args.revs.append(token)
            continue
        if token == "--":
            seen_dashdash = True
            continue
        if token == "--verify":
            args.verify = True
            continue
        if token in ("-q", "--quiet"):
            args.quiet = True
            continue
        if token.startswith("-"):
            raise ArgParseError(f"rev-parse: unknown flag: {token}")
        args.revs.append(token)
    return args


def run_rev_parse(
    args: RevParseArgs,
    resolver: RevisionResolver,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"rev-parse: {error}", file=err)
        return 1

    for rev in args.revs:
        try:
            oid = resolver.resolve(rev)
        except (
            RevisionSyntaxError,
            RevisionResolveError,
            InvalidOidError,
            ObjectNotFoundError,
            AmbiguousOidError,
            ObjectCorruptError,
            RefCorruptError,
        ) as e:
            if not args.quiet:
                print(f"rev-parse: {e}", file=err)
            return 1
        print(oid, file=out)
    return 0


