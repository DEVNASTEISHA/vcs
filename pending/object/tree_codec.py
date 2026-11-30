# object/tree_codec.py
"""
Encodes/decodes the body of a `tree` object: `<mode> SP <name> NUL <20-byte oid>`
repeated. Returns/accepts the body only — `hash_and_maybe_store` adds the header.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from object.object_codec import is_valid_oid

TREE_MODE        = 0o040000
_ALLOWED_MODES   = frozenset({TREE_MODE, 0o100644, 0o100755, 0o120000})
_DECODABLE_MODES = _ALLOWED_MODES | {0o160000}
_MODE_TO_TYPE    = {
    TREE_MODE:  "tree",
    0o100644:   "blob",
    0o100755:   "blob",
    0o120000:   "blob",
    0o160000:   "commit",
}
_SPACE           = b" "
_NUL             = b"\x00"
_OID_LEN         = 20
_SLASH           = b"/"


@dataclass(frozen=True)
class TreeEntry:
    mode: int   # 0o040000 | 0o100644 | 0o100755 | 0o120000
    name: str   # single path component, no '/', no NUL
    oid:  str   # 40-hex


# ---- public ---------------------------------------------------------------

def encode_tree(entries: Iterable[TreeEntry]) -> bytes:
    """Body bytes for a `tree` object. Canonically sorted."""
    ordered = sorted(entries, key=_sort_key)
    out = bytearray()
    for entry in ordered:
        out += _encode_entry(entry)
    return bytes(out)


def decode_tree(body: bytes) -> list[TreeEntry]:
    """Parse a `tree` body into entries, in stored order."""
    entries: list[TreeEntry] = []
    pos = 0
    while pos < len(body):
        entry, pos = _decode_entry(body, pos)
        entries.append(entry)
    return entries

def type_of_mode(mode: int) -> str:
    """Map a tree-entry mode to its object type. Raises ValueError."""
    try:
        return _MODE_TO_TYPE[mode]
    except KeyError:
        raise ValueError(f"tree_codec: unknown mode: 0o{mode:o}") from None


# ---- sorting --------------------------------------------------------------

def _sort_key(entry: TreeEntry) -> bytes:
    # git's base_name_compare collapses to: compare `name + (b"/" if tree else b"")`
    # over raw UTF-8 bytes.
    name = entry.name.encode("utf-8")
    if entry.mode == TREE_MODE:
        name += _SLASH
    return name


# ---- encoding -------------------------------------------------------------

def _encode_entry(entry: TreeEntry) -> bytes:
    if entry.mode not in _ALLOWED_MODES:
        raise ValueError(f"tree_codec: unsupported mode: 0o{entry.mode:o}")
    if not entry.name:
        raise ValueError("tree_codec: empty name")
    if "/" in entry.name:
        raise ValueError(f"tree_codec: name must not contain '/': {entry.name!r}")
    if "\x00" in entry.name:
        raise ValueError(f"tree_codec: name contains NUL: {entry.name!r}")
    if not is_valid_oid(entry.oid):
        raise ValueError(f"tree_codec: bad oid: {entry.oid!r}")
    try:
        name_bytes = entry.name.encode("utf-8")
    except UnicodeEncodeError as e:
        raise ValueError(f"tree_codec: name not UTF-8 encodable: {entry.name!r}") from e

    # %o of the mode: 0o040000 -> "40000", 0o100644 -> "100644"
    mode_bytes = format(entry.mode, "o").encode("ascii")
    return mode_bytes + _SPACE + name_bytes + _NUL + bytes.fromhex(entry.oid)


# ---- decoding -------------------------------------------------------------

def _decode_entry(body: bytes, pos: int) -> tuple[TreeEntry, int]:
    space = body.find(_SPACE, pos)
    if space < 0:
        raise ValueError(f"tree_codec: missing space at offset {pos}")

    mode_bytes = body[pos:space]
    if not mode_bytes:
        raise ValueError(f"tree_codec: empty mode at offset {pos}")
    try:
        mode_str = mode_bytes.decode("ascii")
    except UnicodeDecodeError as e:
        raise ValueError(f"tree_codec: non-ASCII mode at offset {pos}") from e
    if any(c not in "01234567" for c in mode_str):
        raise ValueError(f"tree_codec: mode not octal at offset {pos}: {mode_str!r}")
    mode = int(mode_str, 8)
    if mode not in _DECODABLE_MODES:
        raise ValueError(f"tree_codec: unsupported mode at offset {pos}: 0o{mode:o}")

    name_start = space + 1
    nul = body.find(_NUL, name_start)
    if nul < 0:
        raise ValueError(f"tree_codec: missing NUL after name at offset {pos}")
    name_bytes = body[name_start:nul]
    if not name_bytes:
        raise ValueError(f"tree_codec: empty name at offset {pos}")
    if _SLASH in name_bytes:
        raise ValueError(f"tree_codec: name contains '/' at offset {pos}")
    try:
        name = name_bytes.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError(f"tree_codec: name not UTF-8 at offset {pos}") from e

    oid_start = nul + 1
    oid_end   = oid_start + _OID_LEN
    if oid_end > len(body):
        raise ValueError(f"tree_codec: truncated oid at offset {pos}")
    oid = body[oid_start:oid_end].hex()

    return TreeEntry(mode=mode, name=name, oid=oid), oid_end
