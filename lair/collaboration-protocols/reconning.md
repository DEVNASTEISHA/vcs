Description
---

Reconnaissance in this context is the process of gathering technical info about the commands and options to be implemented in the project.

**First and foremost, what is reconnaissance for**?
Reconnaissance is mainly for us to keep a baseline idea and a shallow grasp of the project's design. You could say ==this is the first step we will take for designing the project, and we will do that by reconning the project's commands (init, commit, diff, etc.)==.

Hence, ==in order to keep up with the project's developments and to collaborate as much as possible, it's better to read Recons first==.

==Reconnaissance files== (residing within `recons/`) ==**discuss and critcise** the underlying command's internals==. For example, a reconnaissance file named as `init` should describe `init`'s internal functionalities ==ONLY BRIEFLY==, but should discuss and criticize around it as clearly as possible, even though it may be brief.

==What matters most in a Recon file, is YOUR OPINION about a specific trait of a command== (trait can be anything related to that command, an option, a functionality, etc.).

This structure, even though simple, will construct the main framework of the project. At the end of this phase (reconning) we will have a basic idea of what to implement and what to put aside.

---
Writing a Recon
---

There is no major syntactical constraint in writing a recon. The steps are as follows:
1. You read the description of a command from the references ([here](https://git-scm.com/book/en/v2) (recommended), [here](https://git-scm.com/docs) (quick and straightforward), or [here](https://git-scm.com/docs/gitglossary) (only a glossary)).
2. You then note down the description ALONG WITH your opinions.
	- _==Remember, your opinion about any specific internal trait of a command is the most important part of a recon file's structure==_.
	- _Take `git add` for example. You explain **why did you** OR **why did you not** reject 'this' and 'that' from this command_?

---
Committing
---

A general syntax for committing a recon is as follows:

```Pseudo
git commit -m "recon [ <item>{, <item>}* ]?"

<item> : [ [option]? <option-name> [for]? ]? [cmd]? <plumbing-or-porcelain-cmd-name>
```

`<item>{, <item>}*`:
Indicates that ==you can commit multiple recons simultaneously using Comma Separation==.

`?`Means one or none. Hence `[option]? or [for]? or [anything]*` means you can put the specified text in the Commit Message or not.
This basically means that a single `recon` for `commit -m` is valid enough, but NOT ADVISED to do so.

---
#### Examples

**Valid Examples**:
`git commit -m "recon"`
`git commit -m "recon cmd init"`
`git commit -m "recon option force for cmd init"`
`git commit -m "recon option force for init"`
`git commit -m "recon force for init"`

**Invalid Examples**:
`git commit -m "recon cmd"`
`git commit -m "recon option force"`

---
