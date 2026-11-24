import hashlib

SUPPORTED_TYPES = frozenset({"blob", "tree", "commit"})

_NUL = b"\x00"
_SPACE = b" "
_DIGITS = frozenset(b"0123456789")

# Check whether the given oid is valid
def is_valid_oid(oid: str) -> bool:
    return (
        isinstance(oid, str)
        and len(oid) == 40
        and all(c in "0123456789abcdef" for c in oid)
    )

# Encode Object according to `git` documentation
def encode_object(data: bytes, object_type: str) -> bytes:
    if object_type not in SUPPORTED_TYPES:
        raise ValueError(f"object store: unsupported type: {object_type}")
    if not isinstance(data, bytes):
        raise TypeError("object store: data must be bytes")
    return (
        object_type.encode("ascii")
        + _SPACE
        + str(len(data)).encode("ascii")
        + _NUL
        + data
    )

def decode_object(store: bytes) -> tuple[str, bytes]:
    nul = store.find(_NUL)
    if nul < 0:
        raise ValueError("object store: missing NULL terminator in header")

    header = store[:nul]
    body = store[nul + 1 :]

    object_type, size = _decode_header(header)

    len_body = len(body)
    if len_body != size:
        raise ValueError(f"object store: size mismatch (header={size}), body={len_body}")

    return object_type, body

def _decode_header(header: bytes) -> tuple[str, int]:
    space = header.find(_SPACE)

    if space < 0:
        raise ValueError("object store: missing space in header")

    type_bytes = header[:space]
    size_bytes = header[space + 1 :]

    try:
        object_type = type_bytes.decode("ascii")
    except UnicodeDecodeError as e:
        raise ValueError("object store: non-ASCII type") from e

    if object_type not in SUPPORTED_TYPES:
        raise ValueError(f"object store: unsupported type {object_type!r}")
    if not size_bytes or not all(c in _DIGITS for c in size_bytes):
        raise ValueError("object store: bad size in header")

    return object_type, int(size_bytes)

# Compute the SHA-1 hash of the encodede object
def produce_oid(store: bytes) -> str:
    return hashlib.sha1(store).hexdigest()

