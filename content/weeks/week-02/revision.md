# Week 2 revision sheet — Git

## Mental model
- Working tree: current files.
- Staging area/index: selected content for next commit.
- Local repository: committed history.
- Remote: another repository copy.
- Commit: a snapshot of staged content plus metadata and parent history.
- Branch: movable name/reference to a commit.
- HEAD: current checkout position.

## Core daily loop
```powershell
git status
git diff
git add <file>
git diff --staged
git commit -m "Explain the change"
git log --oneline --graph --decorate --all
```

## Command reference
| Command | Purpose |
|---|---|
| `git init` | Initialise a repository |
| `git clone URL` | Copy a remote repository locally |
| `git status` | Inspect working tree and staging state |
| `git diff` | Show unstaged tracked changes |
| `git diff --staged` | Show staged changes |
| `git add FILE` | Stage selected content |
| `git commit -m "msg"` | Record staged snapshot |
| `git log --oneline` | Compact history |
| `git show COMMIT` | Inspect a commit |
| `git branch` | List branches |
| `git switch -c NAME` | Create and switch to branch |
| `git switch NAME` | Switch branch |
| `git merge NAME` | Merge named branch into current branch |
| `git merge --abort` | Abort an in-progress merge |
| `git restore FILE` | Discard unstaged edits to file |
| `git restore --staged FILE` | Unstage while keeping edits |
| `git revert COMMIT` | Add a commit that reverses another |
| `git reset --soft COMMIT` | Move branch pointer, keep changes staged |
| `git reset COMMIT` | Move pointer, keep changes unstaged |
| `git reset --hard COMMIT` | Move pointer and overwrite index/worktree; destructive |
| `git remote -v` | List remote names and URLs |
| `git fetch origin` | Download remote updates without integrating |
| `git pull` | Fetch and integrate |
| `git push -u origin BRANCH` | Publish branch and set upstream |

## Diff and state checklist
- Untracked: Git is not tracking this new file.
- Modified: tracked file differs from the index/commit.
- Staged: selected content is ready for next commit.
- Clean: no tracked or untracked changes reported.

## Recovery decision table
| Situation | Typical choice | Caution |
|---|---|---|
| Discard unstaged edit | `git restore FILE` | The edit is lost |
| Unstage but keep edit | `git restore --staged FILE` | Edit remains in working tree |
| Undo a shared commit | `git revert COMMIT` | Creates a new commit |
| Rework a local, unshared commit | Understand `git reset` first | Can rewrite local history |
| Merge is in progress and should be abandoned | `git merge --abort` | Only for active merge |

## Glossary
- **Repository:** project files plus version-control history.
- **Index:** another name for the staging area.
- **Commit:** a recorded snapshot in history.
- **Hash:** identifier for a Git object/commit.
- **Branch:** movable reference to a commit.
- **Merge:** integrates histories.
- **Conflict:** Git cannot automatically combine overlapping changes.
- **Remote-tracking branch:** local reference recording the state of a remote branch after fetch.
- **Upstream:** remote branch associated with a local branch.
- **Revert:** creates a new commit that reverses an earlier one.
- **Reset:** moves the current branch reference to another commit.

## Common beginner mistakes
1. Committing without reviewing the staged diff.
2. Assuming `git add` means “save permanently”.
3. Treating Git and GitHub as interchangeable.
4. Editing `.gitignore` and assuming already-tracked files become untracked.
5. Switching branches with uncommitted changes without understanding the result.
6. Resolving a conflict by blindly choosing “ours” or “theirs”.
7. Using `reset --hard` as a universal undo button.
8. Assuming `git fetch` merges changes.
9. Pushing secrets or tokens.
