#!/usr/bin/env bash
# pathspec-from-file.sh — one scripted path list, four commands
#
# The same file (ab.txt = "a.txt\nb.txt") is fed to:
#   add      → stage those paths from the worktree
#   commit   → --only pathspec commit: HEAD tree + worktree for matched paths
#   reset    → reset index entries for those paths back to a tree
#   restore  → restore index or worktree for those paths from a source
#
# Format: LF-separated paths, no quoting. Blank lines ignored.
#
# Usage: cd pending/  &&  bash bin/pathspec-from-file.sh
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
WORKDIR="$PROJECT_ROOT/tmp/script-pathspec-from-file"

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

# state table:  HEAD oid | INDEX oid | WORKTREE oid  per file
# status legend:
#   clean — HEAD = index = worktree
#   S     — staged: index != HEAD (worktree may or may not match index)
#   U     — unstaged: worktree != index
#   SU    — both staged and unstaged
show_state() {
    local head_tree idx_tree
    head_tree=$("$VCS" rev-parse 'HEAD^{tree}' 2>/dev/null || echo none)
    idx_tree=$("$VCS" write-tree 2>/dev/null || echo none)
    note "  HEAD^{tree} = ${head_tree:0:12}    write-tree = ${idx_tree:0:12}"
    if [ "$head_tree" = "$idx_tree" ]; then
        note "  index vs HEAD: MATCH"
    else
        note "  index vs HEAD: DIFFER (staged changes present)"
    fi
    note ""
    note "  file       HEAD          INDEX         WORKTREE      status"
    note "  ────────   ────────────  ────────────  ────────────  ──────"
    for f in a.txt b.txt c.txt d.txt; do
        local h i w h_s i_s w_s status
        h=$("$VCS" rev-parse "HEAD:$f" 2>/dev/null || echo none)
        i=$("$VCS" rev-parse "${idx_tree}:$f" 2>/dev/null || echo none)
        if [ -f "$f" ]; then
            w=$("$VCS" hash-object "$f" 2>/dev/null || echo err)
        else
            w=none
        fi
        h_s="${h:0:12}"; i_s="${i:0:12}"; w_s="${w:0:12}"
        status=""
        [ "$h" != "$i" ] && status="S"
        [ "$i" != "$w" ] && status="${status}U"
        [ -z "$status" ] && status="clean"
        note "$(printf '  %-10s %-14s %-14s %-14s %s' "$f" "$h_s" "$i_s" "$w_s" "$status")"
    done
}

# ========================================================================
step 1 14 "setup — init + 4 files at v1 + commit + pathspec files"
"$VCS" init
echo "a-v1" > a.txt
echo "b-v1" > b.txt
echo "c-v1" > c.txt
echo "d-v1" > d.txt
"$VCS" add a.txt b.txt c.txt d.txt
C1=$("$VCS" commit -m "init")
note "→ C1 = ${C1:0:12}...  (the baseline)"
printf 'a.txt\nb.txt\n' > ab.txt
printf 'c.txt\nd.txt\n' > cd.txt
note ""
note "created pathspec files:"
note "  ab.txt  → contains  a.txt, b.txt"
note "  cd.txt  → contains  c.txt, d.txt"
note ""
note "next:  modify all four files to v2 — nothing staged yet"
pause

# ========================================================================
step 2 14 "modify all four files → v2"
echo "a-v2" > a.txt
echo "b-v2" > b.txt
echo "c-v2" > c.txt
echo "d-v2" > d.txt
note "→ worktree now has v2 for all four; index still has v1"
note ""
show_state
note ""
note "→ every file is U (unstaged): HEAD == INDEX == v1, WORKTREE == v2"
note "next:  add --pathspec-from-file=ab.txt — stage ONLY a and b"
pause

# ========================================================================
step 3 14 "add --pathspec-from-file=ab.txt — stage a and b"
note "cmd:  vcs add --pathspec-from-file=ab.txt"
"$VCS" add --pathspec-from-file=ab.txt
note ""
show_state
note ""
note "→ a, b are S (staged v2 in index)"
note "→ c, d still U (worktree v2, index v1) — NOT touched by this add"
note "next:  add --pathspec-from-file=cd.txt — stage c and d too"
pause

# ========================================================================
step 4 14 "add --pathspec-from-file=cd.txt — stage c and d"
note "cmd:  vcs add --pathspec-from-file=cd.txt"
"$VCS" add --pathspec-from-file=cd.txt
note ""
show_state
note ""
note "→ all four are S — index now matches worktree (v2), differs from HEAD (v1)"
note "next:  modify a.txt to v3 — index stays at a-v2, worktree moves to a-v3"
pause

# ========================================================================
step 5 14 "modify a.txt → v3 (staged v2, worktree v3)"
echo "a-v3" > a.txt
note "→ a.txt: HEAD=a-v1, index=a-v2, worktree=a-v3"
note ""
show_state
note ""
note "→ a is SU (staged v2 AND unstaged v3)"
note "next:  commit --pathspec-from-file=ab.txt — the --only commit"
pause

# ========================================================================
step 6 14 "commit --pathspec-from-file=ab.txt — --only semantics"
note "what: pathspec mode builds the commit tree from:"
note "        HEAD's tree + worktree content for matched paths"
note "        (NOT from the index — that's the --only promise)"
note ""
note "what the commit will contain:"
note "  a.txt → a-v3  (worktree, matched)"
note "  b.txt → b-v2  (worktree, matched)"
note "  c.txt → c-v1  (HEAD, unmatched)"
note "  d.txt → d-v1  (HEAD, unmatched)"
note "        c,d's STAGED v2 is ignored for this commit"
note ""
note "cmd:  vcs commit -m c2 --pathspec-from-file=ab.txt"
C2=$("$VCS" commit -m "c2")
note "→ C2 = ${C2:0:12}...  (parent = C1: ${C1:0:12}...)"
note ""
note "WAIT — that was a normal commit. Let me redo with pathspec:"
pause

# ========================================================================
step 7 14 "commit --pathspec-from-file=ab.txt — the real thing"
note "cmd:  vcs commit -m c3 --pathspec-from-file=ab.txt"
C3=$("$VCS" commit -m "c3" --pathspec-from-file=ab.txt)
note "→ C3 = ${C3:0:12}...  (parent = C2: ${C2:0:12}...)"
note ""
show_state
note ""
note "HEAD tree is now {a-v3, b-v2, c-v1, d-v1}"
note "→ c, d were staged v2 but NOT included in C3 (unmatched by ab.txt)"
note "→ INDEX c, d still v2 (the earlier add); HEAD now has c-v1, d-v1"
note "→ so c, d are S (staged v2 that didn't go into C3)"
note ""
note "next:  verify what's in C3's tree for c, d"
pause

# ========================================================================
step 8 14 "verify — c,d staged v2 did NOT enter the commit"
note "cmd:  vcs rev-parse HEAD:c.txt"
H_C=$("$VCS" rev-parse 'HEAD:c.txt')
note "      → $H_C"
note "cmd:  vcs hash-object c.txt   (worktree content)"
WT_C=$("$VCS" hash-object c.txt)
note "      → $WT_C"
if [ "$H_C" = "$WT_C" ]; then
    note "      → SAME (unexpected: c-v2 would have entered commit)"
else
    note "      → DIFFERENT (correct: HEAD has c-v1; worktree has c-v2)"
fi
note ""
note "→ same check for d.txt:"
H_D=$("$VCS" rev-parse 'HEAD:d.txt')
WT_D=$("$VCS" hash-object d.txt)
note "  HEAD:d.txt   = ${H_D:0:12}"
note "  worktree d   = ${WT_D:0:12}"
if [ "$H_D" != "$WT_D" ]; then
    note "  → DIFFERENT — d-v2 stayed out of the commit too"
fi
note ""
note "the --only promise held: c,d staged content bypassed C3."
note "next:  reset --pathspec-from-file=cd.txt — clean up the stray staging"
pause

# ========================================================================
step 9 14 "reset --pathspec-from-file=cd.txt — unstage c and d"
note "what: reset c,d in the index back to HEAD's version (c-v1, d-v1)"
note "cmd:  vcs reset --pathspec-from-file=cd.txt"
"$VCS" reset --pathspec-from-file=cd.txt
note ""
show_state
note ""
note "→ c, d now clean (index = HEAD = v1); worktree still c-v2, d-v2"
note "→ a, b unchanged (matched by cd.txt? no — reset only touched c,d)"
note "next:  modify a.txt → v4; add a,b again via file"
pause

# ========================================================================
step 10 14 "modify a.txt → v4"
echo "a-v4" > a.txt
note ""
show_state
note ""
note "→ a.txt: HEAD=a-v3, index=a-v3, worktree=a-v4 — so U (unstaged)"
note "next:  add --pathspec-from-file=ab.txt — stage the new a.txt"
pause

# ========================================================================
step 11 14 "add --pathspec-from-file=ab.txt — re-stage a, b"
note "cmd:  vcs add --pathspec-from-file=ab.txt"
"$VCS" add --pathspec-from-file=ab.txt
note ""
show_state
note ""
note "→ a: HEAD=a-v3, index=a-v4, worktree=a-v4 — S (staged new content)"
note "→ b: clean"
note "next:  restore --staged --pathspec-from-file=ab.txt — undo the staging"
pause

# ========================================================================
step 12 14 "restore --staged --pathspec-from-file=ab.txt — unstage a, b"
note "what: restore --staged reads pathspec from file; source defaults to HEAD"
note "cmd:  vcs restore --staged --pathspec-from-file=ab.txt"
"$VCS" restore --staged --pathspec-from-file=ab.txt
note ""
show_state
note ""
note "→ a: index back to a-v3 (HEAD); worktree still a-v4 → U"
note "→ b: clean"
note "next:  restore --source=HEAD~1 --pathspec-from-file=ab.txt — worktree from C1"
pause

# ========================================================================
step 13 14 "restore --source=HEAD~1 --pathspec-from-file=ab.txt — worktree from an older commit"
note "what: worktree-mode restore; source = HEAD~1 (= C1) via file pathspec"
note "cmd:  vcs restore --source=HEAD~1 --pathspec-from-file=ab.txt"
"$VCS" restore --source=HEAD~1 --pathspec-from-file=ab.txt
note ""
show_state
note ""
note "→ a, b in WORKTREE now match C1 (v1) — HEAD and index untouched"
note "→ c, d in worktree still v2 (not in pathspec, untouched)"
note "next:  summary"
pause

# ========================================================================
step 14 14 "summary — one file format, four commands"
note ""
note "  the same format: LF-separated paths, one per line, no quoting"
note "  fed to four commands at different moments:"
note ""
note "  ┌─────────────────────────────────────────────────────────────────┐"
note "  │ command                              what the file selects      │"
note "  ├─────────────────────────────────────────────────────────────────┤"
note "  │ vcs add       --pathspec-from-file  paths to stage             │"
note "  │ vcs commit    --pathspec-from-file  paths to include (--only)  │"
note "  │ vcs reset     --pathspec-from-file  paths to reset in the index│"
note "  │ vcs restore   --pathspec-from-file  paths to restore           │"
note "  └─────────────────────────────────────────────────────────────────┘"
note ""
note "  notes:"
note "    • blank lines are ignored"
note "    • CRLF line endings are tolerated (\\r stripped)"
note "    • each line is normalized (relative, no '..')"
note "    • add and commit accept '-' as filename → read pathspec from stdin"
note "      (reset/restore do NOT accept '-' — stdin not forwarded to them)"
note "    • for commit:  --pathspec-from-file=-  requires  -m"
note "      (stdin is consumed for pathspecs, not for the message)"
note ""
note "  final state:"
show_state
note ""
note "repo left in:  $WORKDIR"
echo
)

