#!/usr/bin/env bash
# rewrite-last-commit.sh — the "amend without amend" flow
#
# Goal: fix the message of the most recent commit without touching its
# contents. Uses  reset --soft HEAD~1  followed by  commit -m "fixed".
#
# Why it works:
#   reset --soft HEAD~1  →  HEAD moves back one commit.
#                           index + worktree are NOT touched.
#                           So the index still holds the (typo'd) commit's tree.
#   commit -m "fixed"    →  new commit built from that same index (same tree),
#                           with the typo commit's parent (the new HEAD)
#                           and a fresh message.
#
# Result:  same tree, same parent, different message → different oid.
#          The original (typo'd) commit becomes unreachable but stays in
#          the object store (objects are never deleted by reset --soft).
#
# Usage: cd pending/  &&  bash bin/rewrite-last-commit.sh
# Pauses between steps — press Enter to continue.

set +u +e +H

if [ ! -x "./bin/vcs" ]; then
    echo "error: run from pending/ (cwd: $(pwd))" >&2
    return 1 2>/dev/null || exit 1
fi

(
set -euo pipefail
set +H

PROJECT_ROOT="$(pwd)"
VCS="$PROJECT_ROOT/bin/vcs"
WORKDIR="$PROJECT_ROOT/tmp/script-rewrite-last-commit"

rm -rf "$WORKDIR"
mkdir -p "$WORKDIR"
cd "$WORKDIR"

step() {
    echo
    echo "════════════════════════════════════════════════════════════════"
    printf '  STEP %s/%s — %s\n' "$1" "$2" "$3"
    echo "════════════════════════════════════════════════════════════════"
}

note() { printf '  %s\n' "$@"; }

pause() {
    echo
    printf '  press Enter to continue... '
    read -r _ < /dev/tty || true
    echo
}

show_commit() {
    local oid="$1"
    note "  commit $oid"
    "$VCS" cat-file -p "$oid" 2>/dev/null | sed 's/^/    /'
}

# ========================================================================
step 1 15 "setup — init + baseline commit C1"
"$VCS" init
echo "a-v1" > a.txt
echo "b-v1" > b.txt
"$VCS" add a.txt b.txt
C1=$("$VCS" commit -m "c1: initial")
note ""
note "→ C1 = $C1"
note ""
note "C1 tree  = $("$VCS" rev-parse 'HEAD^{tree}')"
note "C1 files = { a.txt: a-v1, b.txt: b-v1 }"
pause

# ========================================================================
step 2 15 "MISTAKE — modify + commit with a typo'd message"
echo "a-v2" > a.txt
"$VCS" add a.txt
C2_TYPO=$("$VCS" commit -m "c2: added fuetare Xx")
note ""
note "→ C2_TYPO = $C2_TYPO"
note ""
note "what just happened:"
note "  a.txt changed  v1 → v2"
note "  commit message 'c2: added fuetare Xx'  (typo: 'fuetare Xx')"
note "  parent = C1"
pause

# ========================================================================
step 3 15 "inspect the typo commit — see the bad message"
note "cmd:  vcs cat-file -p \$C2_TYPO"
show_commit "$C2_TYPO"
note ""
note "→ note the message line — that's the typo we want to fix"
note ""
note "→ note also:  tree  and  parent  — we will preserve both"
pause

# ========================================================================
step 4 15 "current state — HEAD = C2_TYPO"
show_commit "$C2_TYPO"
note ""
note "rev-list HEAD:"
"$VCS" rev-list HEAD | sed 's/^/    /'
note ""
note "worktree a.txt = $(cat a.txt)"
note "worktree b.txt = $(cat b.txt)"
pause

# ========================================================================
step 5 15 "reset --soft HEAD~1 — move HEAD back, keep everything else"
note "cmd:  vcs reset --soft HEAD~1"
"$VCS" reset --soft HEAD~1
note ""
note "→ HEAD is now:"
"$VCS" rev-parse HEAD | sed 's/^/    /'
note ""
note "expected:  $C1  (which is C2_TYPO's parent)"
pause

# ========================================================================
step 6 15 "verify — index and worktree did not move"
note "the reset --soft promise:  HEAD moves only"
note ""
note "HEAD tree  = $("$VCS" rev-parse 'HEAD^{tree}')"
note "write-tree = $("$VCS" write-tree)"
note "             ^^^  index tree — should still equal C2_TYPO's tree"
note ""
note "C2_TYPO tree = $("$VCS" rev-parse "$C2_TYPO^{tree}")"
note ""
if [ "$("$VCS" write-tree)" = "$("$VCS" rev-parse "$C2_TYPO^{tree}")" ]; then
    note "  ✓ index tree == C2_TYPO's tree"
else
    note "  ✗ index tree differs from C2_TYPO's tree (unexpected!)"
fi
note ""
note "worktree a.txt = $(cat a.txt)   (still a-v2, untouched)"
note "worktree b.txt = $(cat b.txt)   (still b-v1, untouched)"
note ""
note "→ index and worktree stayed exactly as they were after the typo commit."
note "→ HEAD alone moved back one commit."
pause

# ========================================================================
step 7 15 "side effect — HEAD's tree differs from the index now"
note "HEAD  tree  = $("$VCS" rev-parse 'HEAD^{tree}')   (= C1's tree)"
note "index tree  = $("$VCS" write-tree)   (= C2_TYPO's tree)"
note ""
if [ "$("$VCS" rev-parse 'HEAD^{tree}')" != "$("$VCS" write-tree)" ]; then
    note "  ✓ they differ  →  index has 'staged changes' relative to HEAD"
    note "  that 'staged change' is exactly the tree that was in C2_TYPO"
fi
note ""
note "→ this is the setup commit relies on:  HEAD has C1's tree,"
note "  index has C2_TYPO's tree → write-tree produces C2_TYPO's tree"
note "  → commit will build a new commit with that tree"
pause

# ========================================================================
step 8 15 "commit -m <fixed message> — rebuild the commit"
note "cmd:  vcs commit -m 'c2: added feature X'"
C2_FIXED=$("$VCS" commit -m "c2: added feature X")
note ""
note "→ C2_FIXED = $C2_FIXED"
note ""
note "what commit did:"
note "  tree  = write-tree (index) = C2_TYPO's tree"
note "  parent = current HEAD        = C1"
note "  message = 'c2: added feature X'  (fixed)"
pause

# ========================================================================
step 9 15 "compare C2_TYPO vs C2_FIXED — only the message differs"
echo
note "── C2_TYPO  (the original, now unreachable) ──"
show_commit "$C2_TYPO"
echo
note "── C2_FIXED  (the rewrite, reachable via HEAD) ──"
show_commit "$C2_FIXED"
pause

# ========================================================================
step 10 15 "verify — same tree, same parent, different message, different oid"
note "same?"
T_TYPO=$("$VCS" rev-parse "$C2_TYPO^{tree}")
T_FIXED=$("$VCS" rev-parse "$C2_FIXED^{tree}")
if [ "$T_TYPO" = "$T_FIXED" ]; then
    note "  ✓ trees match:         $T_TYPO"
else
    note "  ✗ trees differ:  $T_TYPO  vs  $T_FIXED"
fi

P_TYPO=$("$VCS" rev-parse "$C2_TYPO~1")
P_FIXED=$("$VCS" rev-parse "$C2_FIXED~1")
if [ "$P_TYPO" = "$P_FIXED" ]; then
    note "  ✓ parents match:       $P_TYPO  (= C1)"
else
    note "  ✗ parents differ"
fi

if [ "$C2_TYPO" != "$C2_FIXED" ]; then
    note "  ✓ commit oids differ:"
    note "      C2_TYPO  = $C2_TYPO"
    note "      C2_FIXED = $C2_FIXED"
fi
note ""
note "→ only the message changed, yet the oid is entirely different:"
note "    the commit oid is the SHA-1 of the whole encoded object"
note "    (tree + parent + author + committer + message), so any change"
note "    in the message produces a completely new oid."
pause

# ========================================================================
step 11 15 "history — rev-list shows the fixed chain, not the typo commit"
note "cmd:  vcs rev-list HEAD"
"$VCS" rev-list HEAD | sed 's/^/    /'
note ""
note "expected:  C2_FIXED, C1  —  C2_TYPO not shown"
note ""
if "$VCS" rev-list HEAD | grep -q "$C2_TYPO"; then
    note "  ✗ C2_TYPO is still reachable (unexpected!)"
else
    note "  ✓ C2_TYPO is NOT in HEAD's history"
fi
note ""
note "→ rev-list walks parent links from HEAD;  C2_TYPO has no path"
note "  from HEAD because C2_FIXED took its place as C1's child."
pause

# ========================================================================
step 12 15 "C2_TYPO still exists — unreachable, not deleted"
note "cmd:  vcs cat-file -p \$C2_TYPO"
show_commit "$C2_TYPO"
note ""
note "→ C2_TYPO is orphaned in the object store — nothing points to it"
note "  but it is still readable. object files are content-addressed and"
note "  reset --soft never removes them."
note ""
note "in a real Git workflow, unreachable objects are cleaned by  gc  "
note "(our VCS has no gc — they simply accumulate)."
pause

# ========================================================================
step 13 15 "what if we changed nothing else? — alternative: --amend"
note "the whole flow we just did:"
note ""
note "  $ vcs reset --soft HEAD~1"
note "  $ vcs commit -m 'c2: added feature X'"
note ""
note "is exactly what  git commit --amend -m 'c2: added feature X'  does."
note ""
note "git's --amend is a shortcut for those two steps when nothing else"
note "needs to change. our recon explicitly excludes  --amend  from scope;"
note "the two-command flow is the supported equivalent."
note ""
note "extra benefits of the two-command form:"
note "  • you can inspect state between the two steps"
note "  • you can also ADD more files to the index in between — the new"
note "    commit will then have a DIFFERENT tree than the original"
note "  • you can change the parent by doing other resets first"
note ""
note "in short: reset --soft + commit is the general 'replace the last"
note "commit' primitive; --amend is the one-step convenience for the"
note "common case."
pause

# ========================================================================
step 14 15 "bonus — use the same trick to ADD a forgotten file"
note "state:  HEAD = C2_FIXED, worktree a=a-v2 b=b-v1"
note "        we now realize b.txt should have been updated too"
echo "b-v2" > b.txt
"$VCS" add b.txt
note ""
note "step A:  modify b.txt (v1 → v2) + add b.txt"
note "         index now has {a-v2, b-v2}  →  tree differs from C2_FIXED"
note ""
note "step B:  we want to REPLACE C2_FIXED with a commit that has both"
note "         a-v2 and b-v2 — without losing the 'c2: added feature X' message"
note ""
note "cmd:  vcs reset --soft HEAD~1     (HEAD back to C1, index still has both files)"
"$VCS" reset --soft HEAD~1
note "cmd:  vcs commit -m 'c2: added feature X'"
C2_FIXED2=$("$VCS" commit -m "c2: added feature X")
note ""
note "→ C2_FIXED2 = $C2_FIXED2"
note "→ a different oid from C2_FIXED  (tree now includes b-v2)"
note ""
note "tree of C2_FIXED2  = $("$VCS" rev-parse "$C2_FIXED2^{tree}")"
note "tree of C2_FIXED   = $("$VCS" rev-parse "$C2_FIXED^{tree}")"
if [ "$("$VCS" rev-parse "$C2_FIXED2^{tree}")" != "$("$VCS" rev-parse "$C2_FIXED^{tree}")" ]; then
    note "  ✓ trees now differ (as expected — b-v2 is in the new one)"
fi
note ""
note "→ reset --soft + commit isn't just for message fixes;"
note "  it's the general 'redo the last commit' primitive."
pause

# ========================================================================
step 15 15 "summary"
note ""
note "  ┌─────────────────────────────────────────────────────────────────┐"
note "  │ replace-last-commit via two commands:                          │"
note "  ├─────────────────────────────────────────────────────────────────┤"
note "  │   vcs reset --soft HEAD~1                                      │"
note "  │   vcs commit -m '<new message>'                                │"
note "  └─────────────────────────────────────────────────────────────────┘"
note ""
note "  what changes:"
note "    • HEAD moves back then forward"
note "    • a NEW commit object is created"
note "    • the OLD commit object is left in the object store (unreachable)"
note "    • the OLD commit's tree + parent become the NEW commit's tree + parent"
note ""
note "  what does NOT change:"
note "    • the index (unless you modify it between the two commands)"
note "    • the worktree"
note "    • the OLD commit's tree object (still addressable)"
note "    • the OLD commit's parent (unchanged)"
note ""
note "  variants:"
note "    • fix message only         → exactly the flow above"
note "    • fix message + add files  → add between reset --soft and commit"
note "    • fix message + drop file  → reset --staged <path> then commit"
note "    • drop the commit entirely → reset --mixed HEAD~1"
note "    • discard the commit       → reset --hard HEAD~1"
note ""
note "  the corresponding git command is  git commit --amend  which"
note "  wraps this two-step sequence (excluded from our scope)."
note ""
note "repo left in:  $WORKDIR"
note "  HEAD       = $("$VCS" rev-parse HEAD)"
note "  C2_TYPO    = $C2_TYPO  (unreachable, still readable)"
note "  C2_FIXED   = $C2_FIXED  (unreachable — superseded by C2_FIXED2)"
note "  C2_FIXED2  = $C2_FIXED2  (current HEAD)"
echo
)


