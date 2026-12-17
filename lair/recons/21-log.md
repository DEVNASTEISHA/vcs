#### NAME

`vcs-log` — Show commit logs.

---
#### SYNOPSIS

```text
vcs log [-n <number> | --max-count=<number>] [--skip=<number>]
        [--reverse] [--oneline] [-p | -u | --patch]
        [-U<n> | --unified=<n>] [--] [<revision>]
```

---
#### DESCRIPTION

Shows the commit logs starting from `<revision>` (defaulting to `HEAD`) and walking backwards through parent links to the root commit.

Each commit is displayed with its OID, author, formatted date, and indented commit message (or compact `<short-oid> <subject>` with `--oneline`), and optionally its unified diff patch when `-p` is given.

> **Composition over plumbing**
> `vcs log` wraps `rev-list` (to enumerate commit OIDs in order), `CommitReader` (to decode commit headers/messages), `RevisionResolver` (to accept `HEAD`, `HEAD~N`, or OID prefixes), and `diff-tree -r --root -p` (when `-p` is requested).

---
#### OPTIONS

##### ==🔴Options that need not be implemented==

| Option | Reason |
| --- | --- |
| `--graph`, `--decorate`, `--all`, `--branches`, `--tags` | Single linear branch and no tags; commit history has no forks or merges. |
| `--merges`, `--no-merges`, `--first-parent` | Commits in this VCS have at most one parent; merges do not exist. |
| `--topo-order`, `--date-order`, `--author-date-order` | Linear history has a single deterministic parent-link order. |
| `--grep`, `--author`, `--since`, `--until`, `-S`, `-G` | Advanced filtering/pickaxe search out of scope for MVP. |
| `--stat`, `--numstat`, `--shortstat`, `--pretty=<custom>` | Deferred presentation formats; OCP `LogEntryFormatter` allows adding them later without changing log traversal. |

---

##### ==🟡Options that have to be implemented==

| Option | Infrastructure mapping |
| --- | --- |
| `<revision>` (default `HEAD`) | Resolved via `RevisionResolver` (supports `HEAD`, `HEAD~N`, OID prefixes) then passed as full 40-hex OID to `rev-list`. |
| `-n <number>` / `--max-count=<number>` | Forwarded directly to `rev-list` (`WalkOptions.max_count`). |
| `--skip=<number>` | Forwarded directly to `rev-list` (`WalkOptions.skip`). |
| `--reverse` | Forwarded directly to `rev-list` (`WalkOptions.reverse`). |
| `--oneline` | Switches OCP formatter from `MediumLogFormatter` to `OnelineLogFormatter` (`<oid[:7]> <subject>`). |
| `-p` / `-u` / `--patch` (with `-U<n>`) | Delegates per-commit patch rendering to `diff-tree -r --root -p`. |

---

##### ==🟣Options that may be implemented or not==

| Option | Gap |
| --- | --- |
| `<pathspec>...` (history limited to specific paths) | Requires per-commit tree filtering; easy future extension over `diff-tree`. |
| `--abbrev-commit` / `--no-abbrev-commit` | Cosmetic OID length toggle; `--oneline` already abbreviates to 7 chars. |
