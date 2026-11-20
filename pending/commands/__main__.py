# commands/__main__.py
import sys

from commands import dispatch


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python -m commands <command> [<args>...]", file=sys.stderr)
        return 129
    return dispatch(sys.argv[1], sys.argv[2:], sys.stdin, sys.stdout, sys.stderr)


if __name__ == "__main__":
    sys.exit(main())

