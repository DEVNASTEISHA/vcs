from __future__ import annotations

from dataclasses import dataclass, field
from typing import TextIO

from errors.errors import (
    ArgParseError,
    RefCorruptError,
    RefGuardMismatchError,
)
from refs.guard import Guard, NoGuard, RequireAbsent, RequireOid
from refs.ref_reader import ACCEPTED_REFS
from refs.ref_writer import RefWriter


_ZERO = "0" * 40


def _is_full_oid(s: str) -> bool:
    return len(s) == 40 and all(c in "0123456789abcdef" for c in s)


@dataclass
class UpdateRefArgs:
    delete:  bool = False
    ref:     str | None = None
    new_oid: str | None = None
    guard:   Guard = field(default_factory=NoGuard)

    def validate(self) -> str | None:
        if self.ref is None:
            return "missing <ref>"
        if self.ref not in ACCEPTED_REFS:
            return f"unsupported ref: {self.ref!r}"
        if self.delete:
            if isinstance(self.guard, RequireAbsent):
                return "-d cannot be used with an absent-guard"
        else:
            if self.new_oid is None:
                return "missing <new-oid>"
            if not _is_full_oid(self.new_oid):
                return f"<new-oid> not 40-hex: {self.new_oid!r}"
            if self.new_oid == _ZERO:
                return "<new-oid> may not be the zero oid (use -d to delete)"
        return None


def _parse_old_oid(raw: str) -> Guard:
    if raw == "" or raw == _ZERO:
        return RequireAbsent()
    if _is_full_oid(raw):
        return RequireOid(raw)
    raise ArgParseError(f"update-ref: <old-oid> not 40-hex: {raw!r}")


def parse_update_ref(argv: list[str]) -> UpdateRefArgs:
    args = UpdateRefArgs()
    positionals: list[str] = []
    seen_dashdash = False

    for token in argv:
        if seen_dashdash:
            positionals.append(token)
            continue
        if token == "--":
            seen_dashdash = True
            continue
        if token in ("-d", "--delete"):
            args.delete = True
            continue
        if token.startswith("-") and token != "-":
            raise ArgParseError(f"update-ref: unknown flag: {token}")
        positionals.append(token)

    if args.delete:
        if len(positionals) not in (1, 2):
            raise ArgParseError("update-ref: -d requires <ref> [<old-oid>]")
        args.ref = positionals[0]
        if len(positionals) == 2:
            args.guard = _parse_old_oid(positionals[1])
    else:
        if len(positionals) not in (2, 3):
            raise ArgParseError(
                "update-ref: requires <ref> <new-oid> [<old-oid>]"
            )
        args.ref = positionals[0]
        args.new_oid = positionals[1]
        if len(positionals) == 3:
            args.guard = _parse_old_oid(positionals[2])

    return args


def run_update_ref(
    args: UpdateRefArgs,
    refs: RefWriter,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"update-ref: {error}", file=err)
        return 1

    try:
        if args.delete:
            refs.delete(args.ref, args.guard)
        else:
            refs.update(args.ref, args.new_oid, args.guard)
    except (ArgParseError, RefGuardMismatchError, RefCorruptError, OSError) as e:
        print(f"update-ref: {e}", file=err)
        return 1
    return 0


