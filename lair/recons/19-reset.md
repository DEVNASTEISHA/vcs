#### NAME

`vcs reset` — Reset current HEAD to the specified state

---
#### SYNOPSIS

```text
vcs reset [-q] [<tree-ish>] [--] <pathspec>…
vcs reset [-q] [--pathspec-from-file=<file> [--pathspec-file-nul]] [<tree-ish>]
vcs reset [--soft | --mixed [-N] | --hard | --merge | --keep] [-q] [<commit>]
```

---
#### DESCRIPTION

In the first two forms, copy entries from `<tree-ish>` to the index. In the last form, set the current branch head (`HEAD`) to `<commit>`, optionally modifying index and working tree to match. The `<tree-ish>`/`<commit>` defaults to `HEAD` in all forms.

`vcs reset <pathspec>` is the opposite of `vcs add <pathspec>`. This command is equivalent to `vcs restore [--source=<tree-ish>] --staged <pathspec>`.

---
#### OPTIONS
##### ==🔴options that need not be implemented==

| Option                                             | Reason                                                                  |
| -------------------------------------------------- | ----------------------------------------------------------------------- |
| `--merge`                                          | Resets out of a conflicted merge; no merging exists in project.         |
| `-p` / `--patch`                                   | Interactive hunk selection; no diff + TUI infrastructure exists.        |
| `-U<n>` / `--unified=<n>`                          | Only meaningful with `-p`.                                              |
| `--inter-hunk-context=<n>`                         | Only meaningful with `-p`.                                              |
| `--recurse-submodules` / `--no-recurse-submodules` | Submodules not modeled; gitlink rejected in tree/index/checkout layers. |
| `-N` / `--intent-to-add`                           | Index model lacks intent-to-add flag (Category 3 blocker).              |

---

#### ==🟡🔵options that may or may not be implemented==, check the table

| Option | Infrastructure mapping |
|---|---|
| `--soft <commit>` | Does not touch index or working tree; only resets HEAD to `<commit>`. Map to `rev-parse` + `update-ref HEAD`. |
| `--mixed <commit>` | Resets index but not working tree. Default mode. Map to `rev-parse` + `update-ref` + `read-tree <commit>`. |
| `--hard <commit>` | Resets index and working tree; discards tracked changes. Map to `update-ref` + `read-tree` + `checkout-index -a -f`. Extras deletion (files in index but not in target tree) requires `diff-index --cached <target> --name-status` + `WorkTreeWriter.remove`. |
| `--keep <commit>` | Resets index and updates working tree files that differ between `<commit>` and HEAD, but aborts if a file has local changes. Pre-flight check: `diff-files --quiet` (exit 1 = dirty → abort). |
| `-q` / `--quiet` | Accept-and-ignore; `update-ref`, `read-tree`, `checkout-index` are silent on success. |
| `--refresh` / `--no-refresh` | Refresh index after a mixed reset. Defaults to active. Map to `update-index --refresh` after `--mixed`. |
| `<commit>` | Target resolution. Map to `RevisionResolver.resolve`. Defaults to `HEAD`. |
| `<pathspec>...` (path mode) | Opposite of add. Map to `lookup_path` on HEAD tree + `update-index --index-info` / `--force-remove`. Explicit paths only; directory/glob expansion via `ls-files -c` filtering. |
| `--pathspec-from-file=<file>` | Read pathspec list from file. Simplified: literal LF-separated lines, no `core.quotePath` quoting. Feeds the same pathspec expansion as positional `<pathspec>...`. |
| `--pathspec-file-nul` | Paired with `--pathspec-from-file`. NUL separator instead of LF. Reuses `vcs/cli_paths.iter_stdin_lines(stdin, nul=True)` for stdin; equivalent `.read().split("\0")` for file. |

---
