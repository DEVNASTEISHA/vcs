#### NAME

`vcs-read-tree` — Reads tree information into the index.

#### SYNOPSIS

```text
vcs-read-tree [(-m [--trivial] [--aggressive] | --reset | --prefix=<prefix>)
				 [-u | -i]] [--index-output=<file>] [--no-sparse-checkout]
			     (--empty | <tree-ish1> [<tree-ish2> [<tree-ish3>]])
```

#### DESCRIPTION

Reads the tree information given by `<tree-ish`> into the index, but does not actually update any of the files it "caches".

Unlike Git, no merging can be done, since the working branch is a single progressive branch. No potential in diverging and branching. Hence all options concerning merging are typically dropped.

> `<tree-ish`>: The id of the tree `object(s)` to be read.

---
#### OPTIONS

- **`-n`, `--dry-run`**
 Check if the command would error out, without updating the index or the files in the working tree for real.
 > ==🟡This option will be implemented==.
 
- **`-v`**
 Show the progress of checking files out.
 > ==🔴Not necessary==.
 
- **`--prefix=<prefix>`**
  Keep the current index contents, and read the contents of the named tree-ish under the directory at `<prefix>`.The command will refuse to overwrite entries that already existed in the original index file.
  > ==🟣This option can be implemented, but I wonder if it's a waste of time since I'm narrow in deadline==.
- **`--index-output=<file>`**
  Instead of writing the results out to `$VCS_INDEX_FILE`, write to the resulting index in the named file. While the command is operating, the original index files is locked with the same mechanism as usual. The file must allow to be renamed into from a temporary file that is created next to the usual index file; typically this means it needs to be on the same filesystem as the index file itself, and you need write permission to the directories the index file and index output file are located in.
  > ==🟣This option can be implemented, but I wonder if it's a waste of time since I'm narrow in deadline==.
- **`--[no]recurse-submodules`**
  Using `--recurse-submodules` will update the content of all active submodules according to the commit recorded in the superproject by calling `read-tree` recursively, also setting the submodules' HEAD to be detached at that commit.
  > ==🔴Sounds complex and not really useful==.
- **`--no-sparse-checkout`**
  Disable sparse checkout support even if `core.SparseCheckout` is true.
  > **Note**:
  > "Sparse checkout" allows populating the working directory sparsely. It uses the `skip-worktree` bit (see `git-update-index` documentation source) to tell Git whether a file in the working directory is worth looking at.
  > 
  > ==🔴Not gonna implement this==.
- **`--empty`**
  Instead of reading tree `object(s)` into the index, just empty it.
  > ==🟣What is the use case? No implementation if not necessary==.
- **`-q, --quiet`**
  Quiet, suppress feedback messages.
  > ==🟡This option will be implemented==.

---
