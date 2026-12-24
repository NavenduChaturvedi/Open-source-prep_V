# Day 1 — Git's mental model and first-time setup

## Learning targets
Explain what version control solves; distinguish Git from GitHub; understand a repository, commit, branch, and remote; configure Git safely.

## Lecture (25 min)

### 1. Why version control?
Imagine `project-final`, `project-final-new`, `project-final-actually-final`, and `project-final-final2`. These folders are manual snapshots with no reliable explanation of what changed or why. Version control records deliberate snapshots and lets you inspect how a project evolved.

Git is a **distributed version control system**. A local clone contains the project files and its history. You can commit while offline. GitHub is a hosting and collaboration platform that can store Git repositories and add issues, pull requests, reviews, and automation. Git is not GitHub; GitHub is not required for local Git.

### 2. Four places to understand
- **Working tree:** files you currently see and edit.
- **Staging area (index):** the exact changes selected for the next commit.
- **Local repository:** committed history stored by Git, inside `.git`.
- **Remote:** another copy of the repository, commonly hosted on GitHub.

A commit records a snapshot of the staged project state plus metadata such as author, time, message, and parent commit. It is not simply “save all files”. Git commits what you stage.

### 3. Git is content-oriented
Git identifies content and builds history from snapshots. It does not normally store a separate full copy of every file for every commit. For this week, understand the snapshot model; internal object storage can wait.

### 4. Install and configure
Check:
```powershell
git --version
```
If unavailable, install Git for Windows from the official download page, reopen PowerShell, and check again.

Set your commit identity:
```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
```
Inspect:
```powershell
git config --global --list
git config --show-origin --get user.name
```
`--global` applies to your user account. A repository-local setting overrides it for that repository. Do not paste secrets, access tokens, or passwords into Git configuration.

## Demonstration (15 min)
1. Run `git --version`.
2. Set name, email, and default branch.
3. Inspect the values.
4. Draw the flow: working tree → staging area → commit → remote.
5. Explain what happens if you edit a file but never stage it.

## Guided practice (20 min)
Create a lab directory:
```powershell
New-Item -ItemType Directory -Force "$HOME\git-week-02-lab"
Set-Location "$HOME\git-week-02-lab"
git init
git status
```
Git creates a `.git` directory. Do not edit or delete its contents manually.

Create `concepts.md`:
```powershell
@"
# Git concepts

Git is a distributed version control system.
GitHub hosts repositories and collaboration tools.

Working tree: files I am editing.
Staging area: changes selected for the next commit.
Commit: a recorded snapshot in local history.
Remote: another repository copy.
"@ | Set-Content concepts.md
```
Do not commit yet. Run `git status` and explain why the file is untracked.

## Independent challenge (15 min)
In your own words, add a paragraph to `concepts.md` answering:
- Why is Git useful when working alone?
- Why is GitHub not the same thing as Git?
- Why might you stage only part of a file's changes?

Do not stage or commit today.

## Exit check (10 min)
1. What is the staging area for?
2. Can you commit without an internet connection?
3. What does `--global` mean in `git config`?

## Evidence (5 min)
Save a short `day-01-evidence.md` containing your Git version, the config keys you set (do not include private email if you prefer), and your four-part Git flow sketch.

## Further reading
- Pro Git, 1.1–1.7: https://git-scm.com/book/en/v2/Getting-Started-About-Version-Control
- GitHub Docs — About Git: https://docs.github.com/en/get-started/using-git/about-git
- GitHub beginner video: https://www.youtube.com/watch?v=r8jQ9hVA2qs
