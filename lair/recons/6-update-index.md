#### NAME

`vcs-update-index` - Register file contents in the working tree to the index.

#### SYNOPSIS

```synopsis
git update-index
	     [--add] [--remove | --force-remove] [--replace]
	     [--refresh] [-q] [--unmerged] [--ignore-missing]
	     [(--cacheinfo <mode>,<object>,<file>)…​]
	     [--chmod=(+|-)x]
	     [--[no-]assume-unchanged]
	     [--[no-]skip-worktree]
	     [--[no-]ignore-skip-worktree-entries]
	     [--[no-]fsmonitor-valid]
	     [--ignore-submodules]
	     [--[no-]split-index]
	     [--[no-|test-|force-]untracked-cache]
	     [--[no-]fsmonitor]
	     [--really-refresh] [--unresolve] [--again | -g]
	     [--info-only] [--index-info]
	     [-z] [--stdin] [--index-version <n>]
	     [--show-index-version]
	     [--verbose]
	     [--] [<file>…​]
```

---
#### DESCRIPTION

Modifies the index. Each file mentioned is updated into the index and any **needs updating** state is cleared.

> Git documentation has explicitly stated that any **unmerged** or **needs updating** state is cleared. But since I am not planning on implementing merging, I've not stated this above.

The way `vcs update-index` handles files it is told about; can be modified using the various options below.

##### What `update-index` VCS Version Really Does

Once you strip away git's merging baggage, `update-index` is a **transaction over the index** with three possible *input sources*:

**Source 1**: `<file>...` (argv)
- What the user provides: *Paths*,
- What we must do: *Read each from worktree, hash into a blob, stat it, build an entry*.

**Source 2**: `--stdin`
- What the user provides: *Paths, one per line*,
- What we must do: *Same, but paths come from `stdin`*.

**Source 3**: `--index-info`
- What the user provides: *Full entry lines ( `mode SP type SP oid TAB path` path or `mode SP oid SP stage TAB path`)*.
- What we must do: *Parse each line, build the entry directly, no `worktree` read, no hashing*.

The *policy* flags (`--add`, `--remove`) only appear to the first two sources; `--index-info` bypasses them all (it's an explicit "set/remove this exact entry stream).

So the commands is basically: `pick a source -> yield mutations -> apply each to the loaded index -> persist`.

---
#### OPTIONS

- **`--add`**
  If a specified file isn't in the index already then it's added. Default behavior is to ignore new files.
  > This functionality ==🟡will be implemented==.
- **`--remove`**
  If a specified files is in the index but is missing, then it's removed. Default behavior is to ignore removed files.
  > This functionality ==🟡will be implemented==.
- **`--refresh`**
  Looks at the current index and checks to see if updates are needed by checking `stat()` information.
  > I ==🟣don't know about implementing this functionality==.
- **`--q`**
  Quiet. If `--refresh` finds that the index needs an update, the default behavior is to error out. This option makes `vcs update-index` continue anyway.
  > I ==🟣don't know about implementing this functionality==.
  > but ==🔴probably won't==.
- **`--index-info`**
  Read index information from `stdin`.
  > This options ==🟡will be implemented==. Sounds handy in debugging.
- **`--chmod=(+|-)x`**
  Set the execute permissions on the updated files.
  > I ==🟣don't know about implementing this functionality==.
- **`-g, --again`**
  Runs `vcs update-index` itself on the paths whose index entries are different from those of the `HEAD` commit.
  > Though this option seems important, but ==🟣I don't know about implementing this function, nor do I know about its prerequisite infrastructures==.
- **`--unresolve`**
  Restores the needs updating state of a file during a merge if it was cleared by accident.
  > This functionality ==🟡should be implemented IF AND ONLY IF it helps us in reversing the changes, like unstaging the files, etc.==.
- **`--info-only`**
  Do not create objects in the object database for all `<file>` arguments that follow this flag; just insert their object IDs into the index.
  > This option sounds helpful, though ==🟣I've no idea what is the usage for it? If it's useful, then it's going to be implemented==.
- **`--force-remove`**
  Remove the file from the index even when the working directory still has such a file. (Implies `--remove`).
  > This functionality sounds experimental, ==🟣I don't know whether I should implement this or not, but this might be useful for certain cases, like debugging, or experimenting, etc.==.
- **`--replace`**
  By default, when a file `path` exists in the index, `vcs update-index` refuses an attempt to add `path/file` (since a file named `path` exists there).
  Similarly if a file `path/file` exists, a file named `path` cannot be added.
  With `--replace` flag, existing entries that conflict with the entry being added are automatically removed with warning messages.
  > This functionality is useful, but not in frequent cases. ==🟣Considering the scale of my project I don't think that implementing this will be necessary, hence I don't know about implementing this==.
- **`--stdin`**
  Instead of taking a list of paths from the command line, read a list of paths from the standard input.
  > Useful, ==🟡I'll implement this==.
- **`--verbose`**
  Report what is being added and removed from the index.
  > Useful. ==🟡I'll implement this==.
- **`--index-version <n>`**
  Write the resulting index out in the named on-disk format version. Supported versions are 2, 3, and 4. The current default version is 2 or 3, depending on whether extra features are used, such as `git` `add` `-N`. With `--verbose`, also report the version the index file uses before and after this command.
  
  Version 4 performs a simple pathname compression that reduces index size by 30%-50% on large repositories, which results in faster load time. Git supports it since version 1.8.0, released in October 2012, and support for it was added to libgit2 in 2016 and to JGit in 2020. Older versions of this manual page called it "relatively young", but it should be considered mature technology these days.
  > I couldn't figure out the use-case. But since the repository that we're gonna work with is never going to be large, ==🔴so this option won't be implemented==.
- **`--show-index-version`**
  Report the index format version used by the on-disk index file. See `--index-version <n>` above.
  > Unlike to `--index-version` above, ==🟡this option will be implemented==, but will always show 1. Or ==🔴maybe not implement this==.
- **`-z`**
  Only meaningful with `--stdin` or `--index-info`; paths are separated with `NUL` character instead of `LF`.
  > Couldn't figure this out. ==🟣This option seems easy, but don't know what exactly it does, so I don't about implementing it==.
- **`<file>`**
  File to act on. Note that files beginning with `.` are discarded. This includes `./files` and `dir/./file`. The same applies to directories ending with `/` and paths with `//`.

---
#### USING `--refresh`

`--refresh` does not calculate a new sha1 file or bring the index up to date for mode/content changes. But what it **does** do is to "re-match" the stat information of a file with the index, so that you can refresh the index for a file that hasn’t been changed but where the stat entry is out of date.

For example, you’d want to do this after doing a _git read-tree_, to link up the stat index details with the proper files.

---
#### USING `--index-info`

`--index-info` is a more powerful mechanism that lets you feed multiple entry definitions from the standard input, and designed specifically for scripts. It can take inputs of three formats:

1. `mode SP type SP sha1 TAB path`
   This format is to stuff `git` `ls-tree` output into the index.
2. `mode SP sha1 SP stage TAB path`
   This format is to put higher order stages into the index file and matches _git ls-files --stage_ output.

To place a higher stage entry to the index, the path should first be removed by feeding a mode=0 entry for the path, and then feeding necessary input lines in the third format.

For example, starting with this index:

```bash
git ls-files -s
100644 8a1218a1024a212bb3db30becd860315f9f3ac52 0       frotz
```

You can feed the following input to `--index-info`:

```bash
git update-index --index-info
0 0000000000000000000000000000000000000000	frotz
100644 8a1218a1024a212bb3db30becd860315f9f3ac52 1	frotz
100755 8a1218a1024a212bb3db30becd860315f9f3ac52 2	frotz
```

The first line of the input feeds 0 as the mode to remove the path; the SHA-1 does not matter as long as it is well formatted. Then the second and third line feeds stage 1 and stage 2 entries for that path. After the above, we would end up with this:

```bash
git ls-files -s
100644 8a1218a1024a212bb3db30becd860315f9f3ac52 1	frotz
100755 8a1218a1024a212bb3db30becd860315f9f3ac52 2	frotz
```

---
#### CONFIGURATION

The command honors the `filesystem` modes for the file that is being `update-index`ed.

Quite similarly, the symbolic link files are checked out as plain files.

The Git version of this commands checks the inode change time of a file through `core.trustctime` configuration variable. ==🟣But this doesn't seem necessary==.