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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

Version control records how a project changes over time. Without it, people create folders such as `final`, `final-new`, `final-really-final` and hope they can reconstruct what happened. Git stores snapshots and metadata that let you inspect, compare and restore project states. It is distributed: a clone contains repository history, not merely a live connection to a server.

Git and GitHub are different. Git is the version-control system running locally. GitHub is a hosting and collaboration platform built around Git repositories, issues, pull requests, permissions and automation. You can use Git without GitHub, and you can browse GitHub without understanding local Git—but contributing reliably requires both.

Think of Git's core model as three areas: working tree (files you are editing), staging area/index (the exact changes prepared for the next commit), and repository history (committed snapshots). A remote is another repository location, commonly hosted on GitHub. The staging area is not redundant: it lets you create a commit containing only a coherent subset of your current edits.

## Worked example: reason before running

Suppose you changed `README.md` to correct installation instructions and also edited `notes.txt` with personal reminders. You should stage only the README change. `git add README.md` selects that file; `git commit` records the staged version. Your notes remain in the working tree. This is why Git does not simply save every modified file automatically.

## Guided investigation

Draw the three local areas and arrows between them. Then install/check Git, set `user.name` and `user.email`, and run `git config --list --show-origin`. Explain why identity metadata is not the same as GitHub authentication. Create a small repository and inspect `git status` before and after each action.

## Common mistakes and how to recover

A Git commit does not automatically upload anything to GitHub. A configured user name/email does not log you into GitHub. Avoid putting private email in public commits if you do not want it exposed; GitHub provides a no-reply address option.

## Why this matters in open-source engineering

Every open-source contribution depends on understanding where a change exists: uncommitted locally, staged locally, committed locally, pushed to a remote, or proposed through a pull request.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Git & GitHub Crash Course — freeCodeCamp](https://www.youtube.com/watch?v=mAFoROnOfHs)** — Watch 00:00–09:37 for the Git model, Git vs GitHub and local vs remote; use setup from 11:57 onward.
- **[Pro Git — Getting Started](https://git-scm.com/book/en/v2/Getting-Started-About-Version-Control)** — Read the introduction to version control and Git.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
