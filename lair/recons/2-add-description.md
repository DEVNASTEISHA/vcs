```Pseudo
`git` `add` [`--verbose` | `-v`] [`--dry-run` | `-n`] [`--force` | `-f`] [`--interactive` | `-i`] [`--patch` | `-p`]
			[`--edit` | `-e`] [`--`[`no-`]`all` | `-A` | `--`[`no-`]`ignore-removal` | [`--update` | `-u`]] [`--sparse`]
			[`--intent-to-add` | `-N`] [`--refresh`] [`--ignore-errors`] [`--ignore-missing`] [`--renormalize`]
			[`--resolved`] [`--chmod=`(`+`|`-`)`x`] [`--pathspec-from-file=`_<file>_ [`--pathspec-file-nul`]]
			[`--`] [_<pathspec>_…​]
```

#### Description
---
We have four state of files in Git:
1. _Untracked_ files:
	1. _New_ and _Untracked_ files.
	2. _Changed_ and _Untracked_ files.
2. _Tracked_ files:
	1. _Changed_ and _Tracked_ files.
	2. _Not Changed_ and _Tracked_ files.

The command `git add` is **for adding contents** of tracked or untracked, changed or not-changed files **to the index**.

> **Related to** `commit`
> 
> The "**index**" (aka "**staging area**") is what you use to prepare the contents **of the next commit**.
> 
> When running `git commit` without any other arguments, it will only commit **staged changes**.

> **Related to** `status`
> 
> The `git status` command can be used to obtain a summary of which files have changes that are staged for the next commit.

- ==🟡 Note that Git allows tracking ignored files by forcing them to be added as well as some other means. But in my project the `git add` command will in no way add ignored files **at all**==.

---
#### Options
---
##### `<pathspec>...`

Specifying the files to add content from.

`<pathspec>` is specifically used to **limit the scope of operations to some subset of the tree or working tree**. More details are [here](https://git-scm.com/docs/gitglossary).

Fileglobs (e.g., putting `*` for globalizing `*.ext`) can be given to add all matching files within the working tree, including the **modified files** and **newly added files** in the working tree.

> **Related to `git diff`**
> 
> `<pathspec>` is used on the command line of "`git add`" and "`git diff`".

- ==🟡Note that, Git itself tracks removed files as well, but for my project, I am going to make it simpler. **I won't track the removed files**==.

The `pathspec` syntax is as follows:

- Any path matches itself.
- The `pathspec` up to the last slash represents a directory prefix. **The scope of that `pathspec` is limited to that sub-tree**.
- The rest of the `pathspec` is a pattern for the remainder of the path-name.
	- _Paths relative to the directory prefix will be matched against that pattern using `fnamtch()`_.
	- _In particular, `*` and `?` **can** match directory separators_.

```Pseudo
Examples:

Documentation/*.jpg  -- Will match all .jpg files in the Documentation subtree.
```

---
##### `git add -d/--dry-run`

Don't actually add the file(s), just show if they exist and/or will be ignored.

- ==🟡My opinion is that, it's good to implement this, seriously!==

---
##### `git add -i/--interactive`

Add modified contents in the working tree interactively to the index.
`<pathspec>` may be supplied to limit operation to a subset of the working tree.

- ==🟡No opinion on this, I am not implementing the options given in its menu, hence I might not do this==.

---
##### `git add -p/--patch`

Interactively choose hunks of patch between the index and the work tree and add them to the index. This gives the user a chance to review the difference before adding modified contents to the index

- ==🟡I might not implement this yet==.

---
##### `git add --refresh`

Don't add the file(s), but only refresh their stat() information in the index.

- ==🟡This one seems harmless IMO, I might implement it==.

---
##### `git add -p`

The option `-p` is used only if you want to add part of your changes to a file.

---
#### 