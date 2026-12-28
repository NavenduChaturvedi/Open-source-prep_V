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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A repository begins with `git init` or by cloning an existing repository. `git init` creates a new local repository in the current directory. `git clone` copies an existing repository, including its history, and normally configures a remote called `origin`.

The everyday loop is edit → inspect → stage → inspect staged diff → commit. `git status` is the dashboard. `git diff` shows unstaged changes. `git diff --staged` shows what is currently selected for the next commit. `git add` updates the staging area; it does not create a commit. `git commit` records the staged snapshot in local history.

A commit should represent one logical change. A focused commit is easier to review, revert, bisect and explain. A message such as `Fix typo` is weak if the change is broader; `Document Windows setup prerequisites` tells a future reader what the commit accomplishes. Use the imperative mood as a convention: “Add”, “Fix”, “Document”.

## Worked example: reason before running

Edit two files: `README.md` and `scratch.txt`. Run `git status`, stage only README, and inspect `git diff --staged`. Now edit README again. Notice that the new edit is unstaged even though the file already has staged content. Git can hold one version in the index and a newer version in the working tree. Stage the second change only if it belongs in the same commit.

## Guided investigation

Create three commits in a practice repository: initial project skeleton, add a usage example, document setup. Before each commit, inspect both unstaged and staged diffs. After committing, run `git status` and explain why it says the working tree is clean. Make one deliberately unrelated edit and leave it unstaged.

## Common mistakes and how to recover

Do not use `git add .` reflexively. It may stage generated files, secrets or unrelated edits. Read `git status` and `.gitignore`; stage specific paths when learning. Do not commit `.env`, credentials, private keys, large generated folders or personal data.

## Why this matters in open-source engineering

Maintainers appreciate small commits because they can understand the intent and locate regressions. The staging area is your last opportunity to review the exact content that will enter history.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Git & GitHub Crash Course — freeCodeCamp](https://www.youtube.com/watch?v=mAFoROnOfHs)** — Watch 11:57–34:13 for init, status, add, commit and identity. Reproduce commands in a disposable repository.
- **[Official Git documentation](https://git-scm.com/docs)** — Use this to check command options.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
