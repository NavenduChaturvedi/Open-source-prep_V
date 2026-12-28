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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A Git branch is not a full copy of the project. It is a lightweight reference to a commit. Creating a branch gives you a separate line of development while sharing the repository's existing objects. As you commit, the branch reference moves forward. This makes branches cheap and encourages isolated work.

`HEAD` tells Git what you currently have checked out—usually a branch name, which in turn points to a commit. `git switch -c feature/readme-example` creates and switches to a branch. `git branch` lists local branches; `git switch main` returns to main. Keep the default branch stable and create a focused branch for each task.

Branch names should communicate intent: `docs/install-guide`, `fix/csv-parser-empty-file`, or `test/date-parser`. Avoid names such as `new`, `stuff` or `final2`. A branch is a workspace for a change, not a promise that the change is correct.

## Worked example: reason before running

On `main`, create a feature branch and add a section to README. Commit it. Switch back to main and observe that the feature commit is not part of main's current history. Switch to the feature branch again. The files change because Git checks out the snapshot associated with the selected branch.

## Guided investigation

Create `feature/cli-help` from main, make two related commits, and inspect `git log --oneline --graph --all`. Switch between branches and explain why the same file can show different contents. Delete the feature branch only after its work is merged or intentionally abandoned.

## Common mistakes and how to recover

Do not make unrelated changes directly on main. Do not delete a branch simply because it is no longer checked out. Before switching, inspect uncommitted work; Git may block a switch or carry changes in ways you did not expect.

## Why this matters in open-source engineering

Real projects commonly ask contributors to work on a branch and submit a PR from it. Branch isolation keeps the default branch stable and makes the proposed change easier to review.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Git & GitHub Crash Course — freeCodeCamp](https://www.youtube.com/watch?v=mAFoROnOfHs)** — Watch 40:58–45:50 for branch creation and switching.
- **[How Git Branches Work](https://www.freecodecamp.org/news/how-git-branches-work)** — Use the diagrams to reinforce the commit-pointer mental model.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
