# commands/hash_object.py
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

from errors.errors import ArgParseError
from object.object_codec import SUPPORTED_TYPES
from object.object_store import ObjectStore, hash_and_maybe_store


@dataclass
class HashObjectArgs:
    type: str = "blob"
    write: bool = False
    stdin: bool = False
    stdin_paths: bool = False
    files: list[str] = field(default_factory=list)

    def validate(self) -> str | None:
        if self.type not in SUPPORTED_TYPES:
            return f"hash-object: unsupported type: {self.type!r}"
        if self.stdin and self.files:
            return "hash-object: cannot mix --stdin with file arguments"
        if self.stdin and self.stdin_paths:
            return "hash-object: cannot mix --stdin with --stdin-paths"
        if self.stdin_paths and self.files:
            return "hash-object: cannot mix --stdin-paths with file arguments"
        if not self.stdin and not self.stdin_paths and not self.files:
            return "hash-object: nothing to hash"
        return None


def parse_hash_object(argv: list[str]) -> HashObjectArgs:
    args = HashObjectArgs()
    i = 0
    seen_dashdash = False

    while i < len(argv):
        token = argv[i]

        if seen_dashdash:
            args.files.append(token)
            i += 1
            continue

        if token == "--":
            seen_dashdash = True
            i += 1
            continue

        if token == "-w":
            args.write = True
            i += 1
            continue

        if token == "--stdin":
            args.stdin = True
            i += 1
            continue

        if token == "--stdin-paths":
            args.stdin_paths = True
            i += 1
            continue

        if token == "--no-filters":
            i += 1
            continue

        if token == "-t":
            if i + 1 >= len(argv):
                raise ArgParseError("hash-object: missing value for -t")
            args.type = argv[i + 1]
            i += 2
            continue

        if token.startswith("-t") and len(token) > 2:
            args.type = token[2:]
            i += 1
            continue

        if token.startswith("-"):
            raise ArgParseError(f"hash-object: unknown flag: {token}")

        args.files.append(token)
        i += 1

    return args


def run_hash_object(
    args: HashObjectArgs,
    store: ObjectStore,
    stdin: TextIO,
    out: TextIO,
    err: TextIO,
) -> int:
    error = args.validate()
    if error:
        print(f"hash-object: {error}", file=err)
        return 1

    if args.stdin:
        data = stdin.buffer.read()
        oid = hash_and_maybe_store(data, args.type, args.write, store)
        print(oid, file=out)
        return 0

    if args.stdin_paths:
        for line in stdin:
            path = line.rstrip("\n")
            if not path:
                continue
            try:
                data = Path(path).read_bytes()
            except OSError as e:
                print(f"hash-object: {e}", file=err)
                return 1
            oid = hash_and_maybe_store(data, args.type, args.write, store)
            print(oid, file=out)
        return 0

    for path in args.files:
        try:
            data = Path(path).read_bytes()
        except OSError as e:
            print(f"hash-object: {e}", file=err)
            return 1
        oid = hash_and_maybe_store(data, args.type, args.write, store)
        print(oid, file=out)
    return 0
