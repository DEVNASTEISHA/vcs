#### NAME

`vcs-add` — Add file contents to the index

---
#### SYNOPSIS

```text
vcs add [--verbose | -v] [--dry-run | -n] [--force | -f] [--interactive | -i] [--patch | -p]
        [--edit | -e] [--[no-]all | -A | --[no-]ignore-removal | [--update | -u]] [--sparse]
        [--intent-to-add | -N] [--refresh] [--ignore-errors] [--ignore-missing] [--renormalize]
        [--resolved] [--chmod=(+|-)x] [--pathspec-from-file=<file> [--pathspec-file-nul]]
        [--] [<pathspec>...]
```

---
#### DESCRIPTION

Add contents of new or changed files to the index.

> **Note**:
> The "index" (also known as the "staging area") is what you use to prepare the contents of the next commit.
> 
> When you run `vcs commit` without any other arguments, it will only commit staged changes. For example, if you've edited `file.py` and want to commit your changes to that file, you can run:
> ```bash
> vcs add file.py
> vcs commit
> ```

This command can be performed multiple times before a commit. It only adds the content(s) of the specified file(s) at the time the `add` command is run.

> **Note**:
> If you want subsequent changes included in the next commit, then you  must run `vcs add`  again to add the new content to the index.

The `vcs status` command can be used to obtain a summary of which files have changes that are staged for the next commit.

---
#### OPTIONS

We have some infrastructures prepared from the plumbing commands. With these plumbing commands, we can divide `vcs add` options into three categories:
1. Category 1: ==🔴Options that need not be implemented==.
2. ==🟡Options that have to be implemented==.
3. ==🟣Options that are beneficial if implemented but the infrastructure is not sufficient==.

> **Note**:
> Same categorization is done for other porcelain commands.

##### ==🔴Options that need not be implemented== 

| Option                                     | Reason                                                                                                |
| ------------------------------------------ | ----------------------------------------------------------------------------------------------------- |
| `-i` / `--interactive`                     | Interactive TUI menu. No infrastructure. Not necessary at this point.                                 |
| `-p` / `--patch`                           | Not necessary.<br>Also requires `diff-*` infrastructure, even though they're going to be implemented. |
| `-e` / `--edit`                            | Same as `-p`                                                                                          |
| `-U` / `--unified`, `--inter-hunk-context` | Only meaningful with `-p`; not useful without patch mode.                                             |
| `--sparse`                                 | Sparse checkout not modeled.<br>`read-tree` rejects `--no-sparse-checkout`.                           |
| `--renormalize`                            | Not part of what the project follows.                                                                 |
| `--resolved`                               | Requires unmerged/merge state; no merging exists.                                                     |
| `--no-warn-embedded-repo`                  | Submodules not modeled; gitlink rejected by `TreeFlattener`, `IndexCheckout`, `write-tree`.           |
| `--ignore-errors`                          | Contradicts the project's fail-fast policy; `update-index` aborts on first error by design.           |
| `-f` / `--force`                           | No ignore mechanism (`.gitignore`) exists; nothing to force.                                          |

---

##### ==🟡Options that have to be implemented==

| Option                                     | Infrastructure mapping                                                                                                                                                                         |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `<pathspec>...` (explicit file paths only) | `update-index` `FileArgsSource` handles explicit paths; `vcs/cli_paths.normalize_relative_path` normalizes.                                                                                    |
| `-v` / `--verbose`                         | `update-index --verbose` prints `add 'p'` / `update 'p'` / `remove 'p'` via `SetEntry`/`RemoveEntry` verbose strings.                                                                          |
| `-A` / `--all` / `--no-ignore-removal`     | → `update-index --add --remove` (adds new, updates tracked, removes deleted).                                                                                                                  |
| `--no-all` / `--ignore-removal`            | → `update-index --add` (adds new, updates tracked, ignores deleted).                                                                                                                           |
| `-u` / `--update`                          | → `update-index --remove` (no `--add`; tracked only, removals tracked).                                                                                                                        |
| `--refresh`                                | `update-index --refresh` → `RefreshSource` + `UpdateStat` mutation; already implemented.                                                                                                       |
| `--chmod=(+\|- )x`                         | `update-index --chmod` → `SetExecBit` mutation; already implemented.                                                                                                                           |
| `-n` / `--dry-run`                         | Porcelain composes from existing seams: `IndexManager.load`, `Index.contains`/`Index.get`, `hash-object` **without `-w`** (hash-and-compare), `WorkTreeReader.exists`. No new plumbing needed. |

---

##### ==🟣Options that may be implemented or not==

| Option                                                          | Gap                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Directory pathspec** (`add dir/` adds all files under `dir/`) | No worktree walker; `update-index` takes explicit paths only. Needs `worktree/walker.py::iter_files(root)`.<br><br>==🟡Implementing a worktree walker seems necessary==.                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Glob patterns** (`add '*.c'` quoted from shell)               | No glob matcher and no walker. Needs both `iter_files` and `fnmatch`-based filtering.<br><br>==🟣This may be unnecessary at this point, we can keep this for the later, adding it should be implementing a single function, SOLID requires no change in the code but only development, so these additional functionalities should be part of the later-development==.                                                                                                                                                                                                                                                                      |
| `--pathspec-from-file=<file>`                                   | File reading is trivial (`Path.read_text`), but `core.quotePath` C-string quoting rules are not implemented. A **simplified version** (LF/NUL-separated, no quoting, `-` = stdin via `update-index --stdin`) is feasible without new plumbing.<br><br>~~==🟣The simplified version is cheap. However, under SOLID, we can simply put this for the later==~~. Scratch that, I changed my mind: ==🟡This will be implemented==. Reason is, this is useful in final representation of the project, during which we will have to run the project and show the capabilities. Having the contents to be added prepared beforehand is just sound. |


---

##### Summary counts

- **Category 1:** 10 options.
- **Category 2:** 8 options.
- **Category 3:** 6 options.

**Key constraint affecting Category 2 `<pathspec>`:** only explicit file paths. `add .` and `add dir/` land in Category 3 until a worktree walker exists.

Apparently worktree walker is necessary.

