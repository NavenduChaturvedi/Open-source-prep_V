# Day 4 — Branches: work without destabilising main

## Learning targets
Explain a branch as a movable reference to a commit; create and switch branches; make independent commits on a feature branch; inspect branch state.

## Lecture (25 min)

### 1. What a branch is
A branch is not a full copy of the project directory. It is a named reference to a commit. When you commit while on a branch, that branch reference advances to the new commit.

The currently checked-out branch is commonly called `main`. Teams use branches to isolate a feature, bug fix, or experiment from the stable line of work.

### 2. Create and switch
Modern commands:
```powershell
git branch
git switch -c feature/add-glossary
git switch main
```
Equivalent older commands exist (`git checkout`), but learn `switch` for branch movement and `restore` for restoring files because their intent is clearer.

### 3. Branch workflow
1. Start from an up-to-date `main`.
2. Create a focused branch.
3. Make small commits.
4. Test and inspect the branch.
5. Merge it back when ready.

Use names that communicate purpose: `fix/csv-header`, `docs/setup-guide`, `feature/search-filter`.

### 4. HEAD
`HEAD` identifies the commit/branch you currently have checked out. `git status` tells you the current branch. Detached HEAD exists, but is not a target for this beginner week.

## Demonstration (15 min)
```powershell
Set-Location "$HOME\git-week-02-lab"
git switch -c docs/add-glossary
Add-Content concepts.md "`n## Glossary`n- Repository: a project and its Git history."
git add concepts.md
git commit -m "Add repository glossary entry"
git log --oneline --decorate --graph --all
git switch main
```
Notice that the glossary change disappears from the working tree when you switch to `main` because that commit belongs to the other branch.

## Guided practice (20 min)
Create a branch named `feature/command-reference`. Add 5 commands to `commands.md`, commit them, and inspect the graph:
```powershell
git switch -c feature/command-reference
# edit commands.md
git add commands.md
git commit -m "Expand command reference"
git log --oneline --decorate --graph --all
```

## Independent challenge (15 min)
Create a second branch from `main` called `docs/git-workflow`. Add a concise workflow diagram or numbered process to `workflow.md`, then commit. Switch between branches and identify which changes belong to which branch. Do not merge yet.

## Exit check (10 min)
1. Is a branch a complete duplicate of every project file?
2. What does `git switch -c name` do?
3. Why should feature work usually happen on a separate branch?

## Evidence (5 min)
Capture `git branch --list` and `git log --oneline --decorate --graph --all`. Explain what each branch currently points to.

## Further reading
- Pro Git, 3.1 Branches in a Nutshell: https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell
- Pro Git, 3.2 Basic Branching and Merging: https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging
- GitHub Docs — Getting started with Git: https://docs.github.com/en/get-started/learning-to-code/getting-started-with-git
