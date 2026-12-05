from __future__ import annotations

from dataclasses import dataclass

from errors.errors import RevisionSyntaxError


_PEEL_TYPES = frozenset({"commit", "tree", "object"})


@dataclass(frozen=True)
class RevisionExpr:
    base: str
    suffixes: tuple["Suffix", ...]


@dataclass(frozen=True)
class ParentStep:
    n: int = 1


@dataclass(frozen=True)
class Peel:
    type: str


@dataclass(frozen=True)
class PathInTree:
    path: str


Suffix = ParentStep | Peel | PathInTree


def parse_revision(s: str) -> RevisionExpr:
    if not isinstance(s, str) or not s:
        raise RevisionSyntaxError(s, "empty revision")
    if "\x00" in s:
        raise RevisionSyntaxError(s, "contains NUL")

    colon = s.find(":")
    if colon >= 0:
        left = s[:colon]
        path = s[colon + 1:]
        if "~" in path or "^" in path:
            raise RevisionSyntaxError(
                s, "path must not contain '~' or '^'"
            )
        has_path = True
    else:
        left = s
        path = ""
        has_path = False

    base_end = len(left)
    for i, c in enumerate(left):
        if c in "~^":
            base_end = i
            break
    base = left[:base_end]
    suffix_str = left[base_end:]

    if not base:
        raise RevisionSyntaxError(s, "missing base")
    if base == "@":
        base = "HEAD"

    suffixes = _parse_suffixes(s, suffix_str)
    if has_path:
        suffixes = suffixes + (PathInTree(path),)
    return RevisionExpr(base=base, suffixes=suffixes)


def _parse_suffixes(expr: str, s: str) -> tuple[Suffix, ...]:
    out: list[Suffix] = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "~":
            i += 1
            j = i
            while j < len(s) and s[j].isdigit():
                j += 1
            if j == i:
                n = 1
            else:
                n = int(s[i:j])
                if n == 0:
                    raise RevisionSyntaxError(expr, "~0 is not supported")
                i = j
            out.append(ParentStep(n=n))
        elif c == "^":
            i += 1
            if i < len(s) and s[i] == "{":
                end = s.find("}", i + 1)
                if end < 0:
                    raise RevisionSyntaxError(expr, "missing '}' after '^{'")
                type_ = s[i + 1:end]
                if type_ not in _PEEL_TYPES:
                    raise RevisionSyntaxError(
                        expr, f"unsupported peel type: {type_!r}"
                    )
                out.append(Peel(type=type_))
                i = end + 1
            else:
                j = i
                while j < len(s) and s[j].isdigit():
                    j += 1
                if j == i:
                    n = 1
                else:
                    n = int(s[i:j])
                    if n == 0:
                        raise RevisionSyntaxError(expr, "^0 is not supported")
                    if n > 1:
                        raise RevisionSyntaxError(
                            expr,
                            f"^{n} is not supported (commits have at most one parent)",
                        )
                    i = j
                out.append(ParentStep(n=n))
        else:
            raise RevisionSyntaxError(expr, f"unexpected character: {c!r}")
    return tuple(out)


