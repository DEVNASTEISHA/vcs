#### NAME

`git init` - Create an empty Git repository or reinitialize an existing one.

#### SYNOPSIS

```git
`git` `init` [`-q` | `--quiet`] [`--bare`] [`--template=`_<template-directory>_]
			 [`--separate-git-dir` _<git-dir>_] [`--object-format=`_<format>_]
			 [`--ref-format=`_<format>_]
			 [`-b` _<branch-name>_ | `--initial-branch=`_<branch-name>_]
			 [`--shared`[`=`_<permissions>_]] [_<directory>_]
```

#### DESCRIPTION

- This command creates:
	- An empty Git repository - basically a `.git` directory.
	- Subdirectories:
		- `objects/`
			- _The default `<format>` (hash algorithm) for the repository is `sha1`_.
		- `refs/`
			- _The default `<format>` for the repository is `files`_.
		- `refs/heads/`
		- `refs/tags/`
	- Template files:
		- template files
	- An initial branch
		- _The default name for it is `<main>`_.
	- 

> Running `git init` in an existing repository is safe. It won't overwrite things that are already there.
> The primary reason for rerunning `git init` is to simply pick up newly added templates.