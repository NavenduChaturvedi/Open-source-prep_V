# Day 2 — Initialise, stage, commit

## Learning targets
Create a repository, inspect file states, stage selected changes, review the staged diff, and make useful commits.

## Lecture (25 min)

### 1. Initialise versus clone
- `git init` turns an existing directory into a new local repository.
- `git clone <url>` downloads an existing repository, including its history.

Do not run `git init` inside a repository that already exists unless you understand why. Nested repositories are usually accidental.

### 2. The everyday loop
```powershell
git status
# edit files
git diff
git add <file>
git diff --staged
git commit -m "Describe the change"
git status
```
`git status` is your dashboard. `git diff` shows unstaged changes. `git diff --staged` shows what the next commit will contain.

### 3. Staging is a deliberate selection
`git add file.txt` stages the current content of that file. `git add .` stages changes under the current directory; convenient, but risky if you have generated files, secrets, or unrelated edits. Inspect before committing.

### 4. Commit messages
A good message explains the change:
- Good: `Add input validation to CSV parser`
- Weak: `changes`, `stuff`, `final`

Keep commits focused. One commit should represent one coherent change, not an arbitrary pile of unrelated edits.

## Demonstration (15 min)
In yesterday's lab:
```powershell
Set-Location "$HOME\git-week-02-lab"
git status
git add concepts.md
git diff --staged
git commit -m "Add Git concept notes"
git log --oneline
```
Explain each state transition. After the commit, edit the file again and observe that the new edit is not part of the previous commit.

## Guided practice (20 min)
1. Create `commands.md` with a small table of commands you learned.
2. Run `git status`.
3. Stage only `commands.md`.
4. Run `git diff --staged`.
5. Commit with a descriptive message.
6. Add one more section to `concepts.md`; stage and commit it separately.

Useful commands:
```powershell
git status --short
git diff
git diff --staged
git add commands.md
git commit -m "Document core Git commands"
```

## Independent challenge (15 min)
Make two separate commits:
- one adds a short `README.md` describing this lab;
- one adds a `workflow.md` describing your daily Git loop.

Before each commit, inspect the staged diff. If the diff contains something unexpected, do not commit until you understand it.

## Exit check (10 min)
1. What is the difference between `git diff` and `git diff --staged`?
2. Does `git commit` automatically include every modified file?
3. Why might `git add .` be careless in a real project?

## Evidence (5 min)
Record the output of `git log --oneline` and explain what each of your last three commits changed.

## Further reading
- Pro Git, 2.2 Recording Changes: https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository
- GitHub Docs — About Git: https://docs.github.com/en/get-started/using-git/about-git
