#### NAME

`vcs-rev-list` — Lists commit objects in reverse chronological order.

---
#### SYNOPSIS

```synopsis
vcs rev-list [-n <number> | --max-count=<number>] [--skip=<number>]
             [--reverse] [--count] <commit>
```

---
#### DESCRIPTION

Lists commits that are reachable by following the `parent` links from the given `<commit>`, starting from the given commit and walking backwards to the root commit (the commit with no parent).

By default, output is one 40-hex commit OID per line, ordered from newest to oldest.

> ==🟠Technical Note==: Since this VCS maintains a single linear progressive history (at most one parent per commit, no branching or merging), walking commits reduces to following a singly-linked list of `parent` pointers from `<commit>` until `parent` is absent.

> **Related to `log`**
> `vcs log` can be composed directly on top of `rev-list` (to get the ordered commit OIDs) and `cat-file -p` (or commit decoding) to display each commit's metadata and message.

---
#### OPTIONS

- **`<commit>`**
  The starting commit revision (40-hex OID, OID prefix, or an accepted ref such as `HEAD` or `refs/heads/main`).
  > ==🟡Will be implemented==. Essential starting point for traversal.

- **`-n <number>`, `--max-count=<number>`**
  Limit the number of commits to output.
  > ==🟡Will be implemented==. Very useful for `vcs log -n 5` and trivial to support during traversal.

- **`--reverse`**
  Output the commits chosen to be shown in reverse order (oldest to newest).
  > ==🟡Will be implemented==. Cheap flexibility and useful for inspecting history from the initial commit forward.

- **`--count`**
  Print a single number stating how many commits would have been listed, and suppress all other output.
  > ==🟡Will be implemented==. Very simple and handy for testing/debugging history length.

- **`--skip=<number>`**
  Skip `<number>` commits before starting to show the commit output.
  > ==🟣Might implement==. Trivial to add alongside `--max-count`, low cost.

- **`--all`, `--branches`, `--tags`**
  Pretend as if all refs are listed on the command line.
  > ==🔴Won't be implemented==. Our VCS has a single branch and no tags, so multiple ref roots don't exist.

- **`--merges`, `--no-merges`, `--first-parent`, `--min-parents`, `--max-parents`**
  Filter commits based on parent count.
  > ==🔴Won't be implemented==. Commits have at most one parent (no merges exist in this VCS).

- **`--topo-order`, `--date-order`, `--author-date-order`, `--graph`**
  Controls graph ordering and ASCII graph drawing.
  > ==🔴Won't be implemented==. History is strictly linear, so parent-link order is already unique and deterministic.

- **`--since=<date>`, `--until=<date>`, `--author=<pattern>`, `--grep=<pattern>`**
  Filter commits by date, author, or commit message content.
  > ==🔴Won't be implemented== (for MVP). Keeps plumbing focused on traversal; filtering can be added later if needed.

- **`--objects`, `--header`, `--pretty`**
  Show non-commit objects or format commit bodies inline.
  > ==🔴Won't be implemented==. Formatting belongs to `cat-file` and the future `log` porcelain command (separation of concerns).
