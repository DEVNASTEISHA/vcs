"""
IndexCodec (encoder/decoder) is basically a transition between a
+ `list[IndexEntry]` and the on-disk byte format (`DIRC` magic, version 2,
+ `sha1` trailer).

depends `FsStat` and `IndexEntry`, plust the stdlib `hashlib`.

It simply encodes/decodes a `list[IndexEntry]`.
- `encode`: sorts by path, packs each entry with git-v2 layout, appends SHA-1.
- `decode`: validates magic, version, checksum, truncation, padding, raises
  + `IndexCorruptError` on any violation, `IndexEncodeError` on bad input to
  + encode.
"""


# index/index_codec.py
from __future__ import annotations

import hashlib
import struct
from collections.abc import Iterable

from errors.errors import IndexCorruptError, IndexEncodeError
from index.index_entry import IndexEntry
from worktree.fs_stat import FsStat

VERSION = 2

_MAGIC            = b"DIRC"
_ENTRY_SIZE = 62            # 10 * u32 + 20-byte oid + u16 flags
_MAX_PATH_LEN     = 0xFFF         # 12-bit sentinel in flags
_TRAILER_SIZE     = 20            # SHA-1

_header     = struct.Struct(">4sII")   # magic, version, count
_entry_head = struct.Struct(">10I")    # ctime_s..size
_u16        = struct.Struct(">H")      # flags


# ---- public interfaces ------------------------------------------------------------

def encode(entries: Iterable[IndexEntry]) -> bytes:
    ordered = sorted(entries, key=lambda e: e.path)
    out = bytearray(_header.pack(_MAGIC, VERSION, len(ordered)))
    for entry in ordered:
        out += _encode_entry(entry)
    out += hashlib.sha1(out).digest()
    return bytes(out)


def decode(raw: bytes) -> list[IndexEntry]:
    if len(raw) < _header.size + _TRAILER_SIZE:
        raise IndexCorruptError("index_codec: decode: file too short")

    body, trailer = raw[:-_TRAILER_SIZE], raw[-_TRAILER_SIZE:]
    if hashlib.sha1(body).digest() != trailer:
        raise IndexCorruptError("index_codec: decode: checksum mismatch")

    magic, version, count = _header.unpack_from(body, 0)
    if magic != _MAGIC:
        raise IndexCorruptError(f"bad magic: {magic!r}")
    if version != VERSION:
        raise IndexCorruptError(f"index_codec: decode: unsupported version: {version}")

    entries: list[IndexEntry] = []
    offset = _header.size
    for _ in range(count):
        entry, offset = _decode_entry(body, offset)
        entries.append(entry)
    if offset != len(body):
        raise IndexCorruptError(f"index_codec: decode: trailing bytes after entries: {len(body) - offset}")
    return entries


# ---- encoding --------------------------------------------------------------

def _encode_entry(entry: IndexEntry) -> bytes:
    path_bytes = _encode_path(entry.path)
    oid_bytes  = _decode_oid(entry.oid, entry.path)
    mode       = _check_mode(entry.mode, entry.path)
    s          = entry.stat

    if len(path_bytes) >= _MAX_PATH_LEN:
        raise IndexEncodeError(entry.path,
                               f"index_codec: _encode_entry: path too long ({len(path_bytes)} >= {_MAX_PATH_LEN})")
    flags = len(path_bytes)           # stage=0, no assume-valid, no extended

    head = _entry_head.pack(
        s.ctime_s, s.ctime_ns,
        s.mtime_s, s.mtime_ns,
        s.dev, s.ino,
        mode,
        s.uid, s.gid, s.size,
    )
    fixed  = head + oid_bytes + _u16.pack(flags)
    unpadded_len = len(fixed) + len(path_bytes)
    padding = 8 - (unpadded_len % 8)  # 1..8 NUL bytes
    return fixed + path_bytes + (b"\x00" * padding)


def _encode_path(path: str) -> bytes:
    if not isinstance(path, str):
        raise IndexEncodeError("index_entry: _encode_path: <non-str>", "path must be a string")
    if not path:
        raise IndexEncodeError("index_entry: _encode_path: <empty>", "path must not be empty")
    try:
        raw = path.encode("utf-8")
    except UnicodeEncodeError as e:
        raise IndexEncodeError(path, f"index_entry: _encode_path: path not UTF-8 encodable: {e}") from e
    if b"\x00" in raw:
        raise IndexEncodeError(path, "index_entry: _encode_path: path contains NUL")
    return raw


def _decode_oid(oid: str, path: str) -> bytes:
    if not isinstance(oid, str) or len(oid) != 40:
        raise IndexEncodeError(path, f"index_entry: _decode_oid: oid must be 40 hex chars, got {oid!r}")
    try:
        return bytes.fromhex(oid)
    except ValueError:
        raise IndexEncodeError(path, f"index_entry: _decode_oid: oid not hex: {oid!r}") from None


def _check_mode(mode: int, path: str) -> int:
    if not isinstance(mode, int) or not (0 <= mode <= 0xFFFFFFFF):
        raise IndexEncodeError(path, f"index_entry: _decode_oid: mode out of u32 range: {mode!r}")
    return mode


# ---- decoding --------------------------------------------------------------

def _decode_entry(body: bytes, offset: int) -> tuple[IndexEntry, int]:
    if offset + _ENTRY_SIZE > len(body):
        raise IndexCorruptError(f"truncated entry header at offset {offset}")

    (ctime_s, ctime_ns, mtime_s, mtime_ns,
     dev, ino, mode, uid, gid, size) = _entry_head.unpack_from(body, offset)
    cursor = offset + _entry_head.size

    oid_bytes = body[cursor:cursor + 20]
    if len(oid_bytes) != 20:
        raise IndexCorruptError(f"truncated oid at offset {offset}")
    cursor += 20

    (flags,) = _u16.unpack_from(body, cursor)
    cursor += 2

    path_bytes, path_end = _read_path(body, cursor, flags & _MAX_PATH_LEN, offset)

    if b"\x00" in path_bytes:
        raise IndexCorruptError(f"NUL inside path at offset {offset}")
    try:
        path = path_bytes.decode("utf-8")
    except UnicodeDecodeError as e:
        raise IndexCorruptError(f"path not UTF-8 at offset {offset}: {e}") from e

    unpadded_len = _ENTRY_SIZE + len(path_bytes)
    padding      = 8 - (unpadded_len % 8)
    next_offset  = offset + unpadded_len + padding
    if next_offset > len(body):
        raise IndexCorruptError(f"truncated padding at offset {offset}")
    if body[path_end:next_offset] != b"\x00" * padding:
        raise IndexCorruptError(f"non-NUL padding at offset {offset}")

    stat = FsStat(ctime_s=ctime_s, ctime_ns=ctime_ns,
                  mtime_s=mtime_s, mtime_ns=mtime_ns,
                  dev=dev, ino=ino, uid=uid, gid=gid, size=size, mode=mode)
    entry = IndexEntry(path=path, oid=oid_bytes.hex(), mode=mode, stat=stat)
    return entry, next_offset


def _read_path(body: bytes, start: int, claimed_len: int, offset: int) -> tuple[bytes, int]:
    if claimed_len == _MAX_PATH_LEN:                         # long-path sentinel
        nul = body.find(b"\x00", start)
        if nul < 0:
            raise IndexCorruptError(f"unterminated long path at offset {offset}")
        return body[start:nul], nul

    end = start + claimed_len
    if end >= len(body) or body[end] != 0:
        raise IndexCorruptError(f"missing NUL after path at offset {offset}")
    return body[start:end], end
