# Day 6 — Undoing mistakes without making things worse

## Learning targets
Choose the right recovery operation for an unstaged edit, a staged change, or a committed mistake. Understand why `reset --hard` and force-push are dangerous.

## Lecture (25 min)

### 1. First diagnose
Before undoing anything:
```powershell
git status
git diff
git diff --staged
git log --oneline -5
```
Ask: Is the change only in the working tree? Is it staged? Has it been committed? Has it been pushed/shared?

### 2. `git restore`
Discard an unstaged working-tree edit to a tracked file:
```powershell
git restore filename.txt
```
Unstage a file while keeping its working-tree edits:
```powershell
git restore --staged filename.txt
```
The first can discard edits. The second removes the file from the staging area but preserves the edits in the working tree.

### 3. `git revert`
Create a new commit that reverses the effect of an earlier commit:
```powershell
git revert <commit-id>
```
This is usually the safer choice for undoing a commit that has already been shared, because it adds history rather than rewriting shared history.

### 4. `git reset`
Moves the current branch reference to another commit. Its modes differ:
- `--soft`: move the branch pointer; keep changes staged.
- `--mixed` (default): move the pointer; keep changes in the working tree, unstaged.
- `--hard`: move the pointer and overwrite the index and working tree. **This can destroy uncommitted work.**

Do not use `reset --hard` in a real project as a casual “clean up” command. We discuss it conceptually only; no need to execute it this week.

### 5. Shared history rule
Avoid rewriting commits that others may already have based work on. Do not force-push as a beginner recovery technique. Ask a maintainer before rewriting shared history.

## Demonstration (15 min)
In the disposable conflict lab, create a tracked file and commit it. Then:
1. Edit it without staging; inspect `git diff`; use `git restore <file>` and verify.
2. Edit it again; stage it; inspect `git diff --staged`; use `git restore --staged <file>`; verify the edit remains.
3. Commit a harmless change; use `git revert HEAD`; inspect the new history.

## Guided practice (20 min)
Use only the disposable `git-conflict-lab` repository.
```powershell
git status
git log --oneline -5
```
Make one harmless edit, stage it, and unstage it. Then commit a second harmless edit and revert that commit. Confirm that the revert created a new commit.

## Independent challenge (15 min)
For each situation, choose a command and justify it:
- You edited a tracked file but have not staged it; you want to discard the edit.
- You staged a file but want to keep editing it before the next commit.
- A bad commit has already been pushed and teammates may have pulled it.
- You made a local commit that has not been shared and want to rethink the commit structure.

Do not run destructive reset commands to answer these scenarios.

## Exit check (10 min)
1. Which `restore` form unstages without discarding edits?
2. Why is `revert` often suitable for undoing a shared commit?
3. What can `reset --hard` destroy?

## Evidence (5 min)
Make a table with scenario, chosen command, what changes, and whether history is rewritten.

## Further reading
- Pro Git, 2.4 Undoing Things: https://git-scm.com/book/en/v2/Git-Basics-Undoing-Things
- Git documentation — restore: https://git-scm.com/docs/git-restore
- Git documentation — revert: https://git-scm.com/docs/git-revert
- Git documentation — reset: https://git-scm.com/docs/git-reset
