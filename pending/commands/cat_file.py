from __future__ import annotations

from dataclasses import dataclass
from typing import TextIO

from errors.errors import (
    ArgParseError,
    ObjectCorruptError,
    ObjectNotFoundError,
    InvalidOidError,
    AmbiguousOidError,
)
from object.object_codec import SUPPORTED_TYPES
from object.object_store import ObjectStore
from object.objects import read_object, resolve_oid
from object.pretty import get_printer

_FLAG_TO_MODE = {"-t": "type", "-s": "size", "-e": "exists", "-p": "pretty"}


@dataclass
class CatFileArgs:
    mode: str                       # "type" | "size" | "exists" | "content"
    object: str
    expected_type: str | None = None

    def validate(self) -> str | None:
        if self.mode == "content":
            if self.expected_type is None:
                return "expected <type> <object>"
            if self.expected_type not in SUPPORTED_TYPES:
                return f"unsupported type: {self.expected_type!r}"
        else:
            if self.expected_type is not None:
                return "unexpected <type>"
        return None


def parse_cat_file(argv: list[str]) -> CatFileArgs:
    flag: str | None = None
    positionals: list[str] = []
    seen_dashdash = False

    for token in argv:
        if seen_dashdash:
            positionals.append(token)
            continue
        if token == "--":
            seen_dashdash = True
            continue
        if token in _FLAG_TO_MODE:
            if flag is not None:
                raise ArgParseError("cat-file: flags are mutually exclusive")
            flag = token
            continue
        if token.startswith("-"):
            raise ArgParseError(f"cat-file: unknown flag: {token}")
        positionals.append(token)

    if flag is not None:
        if len(positionals) != 1:
            raise ArgParseError(f"cat-file: {flag} expects exactly one <object>")
        return CatFileArgs(mode=_FLAG_TO_MODE[flag], object=positionals[0])

    if len(positionals) != 2:
        raise ArgParseError("cat-file: expected <type> <object>")
    return CatFileArgs(
        mode="content",
        object=positionals[1],
        expected_type=positionals[0],
    )


def run_cat_file(args, store, stdin, out, err) -> int:
    error = args.validate()
    if error:
        print(f"cat-file: {error}", file=err)
        return 1

    try:
        oid = resolve_oid(args.object, store)
        obj = read_object(oid, store)
    except (
        InvalidOidError,
        ObjectNotFoundError,
        AmbiguousOidError,
        ObjectCorruptError,
    ) as e:
        print(f"cat-file: {e}", file=err)
        return 1

    if args.mode == "exists":
        return 0
    if args.mode == "type":
        print(obj.type, file=out)
        return 0
    if args.mode == "size":
        print(obj.size, file=out)
        return 0

        if args.mode == "pretty":
        try:
            get_printer(obj.type).print(obj, out)
        except ValueError as e:
            print(f"cat-file: {ObjectCorruptError(obj.oid, e)}", file=err)
            return 1
        return 0

    if obj.type != args.expected_type:
        print(f"cat-file: expected {args.expected_type}, got {obj.type}", file=err)
        return 1
    out.buffer.write(obj.body)
    return 0
