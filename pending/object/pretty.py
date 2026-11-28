# object/pretty.py
"""
Rendering layer for `cat-file -p` (and, later, `ls-tree`).

- PrettyPrinter protocol: (Object, TextIO) -> None
- RawPrinter: writes the raw body (blob, commit)
- TreePrinter: decode_tree + one `format_tree_entry` line per entry
- format_tree_entry: shared formatter, consumed by ls-tree
- get_printer(type): lookup, raises ValueError on unknown type
"""
from __future__ import annotations

from typing import Mapping, Protocol, TextIO

from object.objects import Object
from object.tree_codec import type_of_mode, decode_tree, TreeEntry


class PrettyPrinter(Protocol):
    def print(self, obj: Object, out: TextIO) -> None: ...


class RawPrinter:
    def print(self, obj: Object, out: TextIO) -> None:
        out.buffer.write(obj.body)


class TreePrinter:
    def print(self, obj: Object, out: TextIO) -> None:
        for entry in decode_tree(obj.body):
            print(format_tree_entry(entry), file=out)


def format_tree_entry(entry: TreeEntry) -> str:
    return f"{entry.mode:06o} {type_of_mode(entry.mode)} {entry.oid}\t{entry.name}"


_PRETTY: Mapping[str, PrettyPrinter] = {
    "blob":   RawPrinter(),
    "commit": RawPrinter(),
    "tree":   TreePrinter(),
}


def get_printer(object_type: str) -> PrettyPrinter:
    try:
        return _PRETTY[object_type]
    except KeyError:
        raise ValueError(f"pretty: no printer for type {object_type!r}") from None


