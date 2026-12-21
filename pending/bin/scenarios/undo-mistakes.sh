#!/usr/bin/env bash
# undo-mistakes.sh — the undo toolkit against one mistake at a time
#
# Three depths of undo, one per location of the mistake:
#   UNDO 1: unstaged edit    → restore <path>           (worktree ← index)
#   UNDO 2: staged edit      → restore --staged <path>  (index ← HEAD)
#                             [+ restore <path> to clean worktree]
#   UNDO 3: committed edit   → reset --<mode> HEAD~1    (HEAD ← HEAD~1)
#                             --soft / --mixed / --hard in ascending cleanup
#
# Usage: cd pending/  &&  bash bin/undo-mistakes.sh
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
WORKDIR="$PROJECT_ROOT/tmp/script-undo-mistakes"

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

show_state() {
    local head head_tree idx_tree a_content
    head=$("$VCS" rev-parse HEAD 2>/dev/null || echo "(unborn)")
    head_tree=$("$VCS" rev-parse 'HEAD^{tree}' 2>/dev/null || echo "(none)")
    idx_tree=$("$VCS" write-tree 2>/dev/null || echo "(none)")
    a_content=$(cat a.txt 2>/dev/null || echo "(missing)")
    note "HEAD:         ${head:0:12}"
    note "HEAD^{tree}:  ${head_tree:0:12}"
    note "write-tree:   ${idx_tree:0:12}"
    if [ "$head_tree" = "$idx_tree" ]; then
        note "index vs HEAD:  MATCH  (index is clean)"
    else
        note "index vs HEAD:  DIFFER (index has staged changes)"
    fi
    note "worktree a.txt: '$a_content'"
}

# ========================================================================
step 1 16 "setup — clean repo with one good commit"
note "what: init, create a.txt = 'good content', add, commit"
"$VCS" init
echo "good content" > a.txt
"$VCS" add a.txt
GOOD=$("$VCS" commit -m "good")
note "→ GOOD commit = ${GOOD:0:12}..."
note ""
show_state
note ""
note "next:  make a mistake in the worktree only (unstaged edit)"
pause

# ========================================================================
step 2 16 "MISTAKE 1 — unstaged edit to a.txt"
note "what: modify a.txt in the worktree. Do NOT add."
echo "bad unstaged edit" > a.txt
note ""
show_state
note ""
note "→ the mistake is ONLY in the worktree; index still matches HEAD"
note "next:  undo with 'restore a.txt' (worktree ← index)"
pause

# ========================================================================
step 3 16 "UNDO 1 — restore a.txt from the index"
note "what: overwrite worktree a.txt with the index version"
note "cmd:  vcs restore a.txt"
"$VCS" restore a.txt
note ""
show_state
note ""
note "done:  unstaged mistake undone — index and HEAD never changed"
note "next:  MISTAKE 2 — stage an edit instead"
pause

# ========================================================================
step 4 16 "MISTAKE 2 — staged edit to a.txt"
note "what: modify a.txt, then 'add' it (the mistake reaches the index)"
echo "bad staged edit" > a.txt
"$VCS" add a.txt
note ""
show_state
note ""
note "→ index DIFFERS from HEAD (staged). worktree also has the bad content."
note "next:  undo with 'restore --staged a.txt' (index ← HEAD)"
pause

# ========================================================================
step 5 16 "UNDO 2a — restore --staged a.txt (index ← HEAD)"
note "what: bring the index entry back to HEAD's version"
note "cmd:  vcs restore --staged a.txt"
"$VCS" restore --staged a.txt
note ""
show_state
note ""
note "→ index MATCHES HEAD again (staged mistake undone)"
note "→ but worktree STILL has 'bad staged edit' — --staged only touched the index"
note "next:  finish the undo — restore the worktree too"
pause

# ========================================================================
step 6 16 "UNDO 2b — restore a.txt (worktree ← index)"
note "what: index is now clean, so restore the worktree from it"
note "cmd:  vcs restore a.txt"
"$VCS" restore a.txt
note ""
show_state
note ""
note "done:  staged mistake fully undone — index and worktree both back to GOOD"
note "next:  MISTAKE 3 — commit a mistake, undo with three reset modes"
pause

# ========================================================================
step 7 16 "MISTAKE 3a — commit a bad change (for --soft)"
note "what: modify a.txt, add, commit — now HEAD itself is bad"
echo "bad-soft" > a.txt
"$VCS" add a.txt
BAD_SOFT=$("$VCS" commit -m "bad-soft-commit")
note "→ new HEAD = ${BAD_SOFT:0:12}... (parent = GOOD: ${GOOD:0:12}...)"
note ""
show_state
note ""
note "next:  UNDO 3a — reset --soft HEAD~1 (only HEAD moves)"
pause

# ========================================================================
step 8 16 "UNDO 3a — reset --soft HEAD~1"
note "what: move HEAD back to GOOD. Index and worktree untouched."
note "cmd:  vcs reset --soft HEAD~1"
"$VCS" reset --soft HEAD~1
note ""
show_state
note ""
note "→ HEAD back at GOOD"
note "→ index DIFFERS from HEAD (still has bad-soft — soft did NOT touch it)"
note "→ worktree still has bad-soft (soft did NOT touch it)"
note "   interpretation: 'un-commit, keeping changes staged'"
note "next:  clean up, then try --mixed"
pause

# ========================================================================
step 9 16 "cleanup — reset --hard HEAD to start fresh"
note "what: bring index and worktree back to GOOD (HEAD already at GOOD)"
note "cmd:  vcs reset --hard HEAD"
"$VCS" reset --hard HEAD
note ""
show_state
note ""
note "next:  MISTAKE 3b — another bad commit, undo with --mixed"
pause

# ========================================================================
step 10 16 "MISTAKE 3b — commit a bad change (for --mixed)"
note "what: modify a.txt, add, commit"
echo "bad-mixed" > a.txt
"$VCS" add a.txt
BAD_MIXED=$("$VCS" commit -m "bad-mixed-commit")
note "→ new HEAD = ${BAD_MIXED:0:12}... (parent = GOOD)"
note ""
show_state
note ""
note "next:  UNDO 3b — reset --mixed HEAD~1 (HEAD + index move)"
pause

# ========================================================================
step 11 16 "UNDO 3b — reset --mixed HEAD~1"
note "what: move HEAD back, rebuild index from GOOD's tree"
note "cmd:  vcs reset --mixed HEAD~1"
"$VCS" reset --mixed HEAD~1
note ""
show_state
note ""
note "→ HEAD back at GOOD"
note "→ index MATCHES GOOD (staged change gone)"
note "→ worktree STILL has 'bad-mixed' (mixed did NOT touch it)"
note "   interpretation: 'un-commit, un-stage, changes remain in worktree'"
note "next:  clean up, then try --hard"
pause

# ========================================================================
step 12 16 "cleanup — reset --hard HEAD again"
note "cmd:  vcs reset --hard HEAD"
"$VCS" reset --hard HEAD
note ""
show_state
note ""
note "next:  MISTAKE 3c — one more bad commit, undo with --hard"
pause

# ========================================================================
step 13 16 "MISTAKE 3c — commit a bad change (for --hard)"
note "what: modify a.txt, add, commit"
echo "bad-hard" > a.txt
"$VCS" add a.txt
BAD_HARD=$("$VCS" commit -m "bad-hard-commit")
note "→ new HEAD = ${BAD_HARD:0:12}... (parent = GOOD)"
note ""
show_state
note ""
note "next:  UNDO 3c — reset --hard HEAD~1 (HEAD, index, worktree ALL move)"
pause

# ========================================================================
step 14 16 "UNDO 3c — reset --hard HEAD~1"
note "what: move HEAD back, rebuild index, overwrite worktree"
note "cmd:  vcs reset --hard HEAD~1"
"$VCS" reset --hard HEAD~1
note ""
show_state
note ""
note "→ HEAD back at GOOD"
note "→ index matches GOOD"
note "→ worktree matches GOOD (bad-hard is GONE — discarded completely)"
note "   interpretation: 'un-commit, un-stage, DISCARD changes'"
note "next:  verify what history looks like"
pause

# ========================================================================
step 15 16 "verify — reachable history"
note "what: walk commits reachable from HEAD"
note "cmd:  vcs rev-list HEAD"
"$VCS" rev-list HEAD | sed 's/^/      /'
note ""
note "→ only one commit is reachable: GOOD"
note "  the three bad-* commits still sit in .vcs/objects/ (unreachable)"
note "  but HEAD cannot see them — they are garbage-collection candidates"
note "next:  summary"
pause

# ========================================================================
step 16 16 "summary — the undo toolkit"
note ""
note "  UNDO 1  unstaged edit    →  restore <path>"
note "          worktree ← index     (HEAD, index untouched)"
note ""
note "  UNDO 2  staged edit      →  restore --staged <path>"
note "          index ← HEAD         (HEAD, worktree untouched)"
note "          + restore <path>     if you also want worktree back"
note ""
note "  UNDO 3  committed edit   →  reset --<mode> HEAD~1"
note "          --soft:  HEAD only moves      (changes → staged)"
note "          --mixed: HEAD + index move    (changes → worktree)"
note "          --hard:  HEAD + index + worktree all move (changes discarded)"
note ""
note "the deeper the mistake, the more layers reset must clean:"
note "  --soft  <  --mixed  <  --hard"
note ""
note "repo left in:  $WORKDIR"
echo
)

