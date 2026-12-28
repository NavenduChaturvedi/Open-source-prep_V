# Day 7 — Remotes: connect local work to the outside world

## Learning targets
Explain local versus remote repositories; clone a repository; inspect remotes; distinguish fetch, pull, and push; publish a branch safely.

## Lecture (25 min)

### 1. What is a remote?
A remote is a named reference to another repository. `origin` is only a conventional name; it is not a special server. A local repository can have several remotes.

```powershell
git remote -v
git remote add origin <repository-url>
git remote show origin
```

### 2. Clone
```powershell
git clone <repository-url>
```
Clone creates a local repository with the remote history and configures a remote (usually `origin`).

### 3. Fetch, pull, push
- `git fetch origin` downloads remote updates and updates remote-tracking references. It does not automatically merge them into your current branch.
- `git pull` fetches and then integrates changes into the current branch (commonly via merge, depending on configuration).
- `git push` sends your local commits to a remote branch.

Do not treat `pull` and `fetch` as synonyms. Fetch lets you inspect what arrived before integrating it.

### 4. Upstream tracking
When you publish a new branch:
```powershell
git push -u origin feature/my-change
```
`-u` sets the upstream relationship so future `git pull` and `git push` can often omit the remote and branch.

### 5. Authentication
Use GitHub's supported authentication flow (browser sign-in through Git Credential Manager, or SSH keys). Never put a password or personal access token directly into a repository URL, source file, or commit.

## Demonstration (15 min)
Create a private or public empty repository on a Git hosting service if an account is available. Add it as `origin`:
```powershell
git remote add origin <your-repository-url>
git remote -v
git push -u origin main
```
If you do not have an account or do not want to publish yet, use a second local bare repository as a remote:
```powershell
git init --bare "$HOME\git-week-02-remote.git"
git remote add origin "$HOME\git-week-02-remote.git"
git push -u origin main
```

## Guided practice (20 min)
Clone a small public repository (for example, the GitHub training repository) into a separate folder:
```powershell
Set-Location "$HOME"
git clone https://github.com/octocat/Hello-World.git
Set-Location Hello-World
git remote -v
git log --oneline -5
git fetch origin
git status
```
Do not push to someone else's repository. The clone is for reading and inspection.

## Independent challenge (15 min)
Use your own remote (hosted or local bare repository):
1. Push `main`.
2. Create a new local branch.
3. Make a small documentation change and commit.
4. Push the branch with `-u`.
5. Inspect `git branch -vv` and `git remote -v`.

## Exit check (10 min)
1. Does `git fetch` automatically merge remote changes into your current branch?
2. What does `git pull` generally combine?
3. Why is `origin` not a magic keyword?
4. Why should tokens never be committed?

## Evidence (5 min)
Provide the output of `git remote -v`, `git branch -vv`, and a successful push (redact private repository names if desired).

## Further reading
- Pro Git, 2.5 Working with Remotes: https://git-scm.com/book/en/v2/Git-Basics-Working-with-Remotes
- GitHub Docs — Getting changes from a remote repository: https://docs.github.com/en/get-started/using-git/getting-changes-from-a-remote-repository
- GitHub Docs — About Git: https://docs.github.com/en/get-started/using-git/about-git

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A remote is a named reference to another repository, often hosted on GitHub. `origin` is the conventional name for the remote you cloned from, but it is only a name—you can rename it. `git remote -v` shows configured fetch and push URLs.

`git fetch origin` downloads remote objects and updates remote-tracking references such as `origin/main`, but does not merge them into your current branch. `git pull` fetches and then integrates changes (often by merge or rebase depending on configuration). `git push` sends local commits to a remote branch. Knowing the difference matters: fetch is an inspection-friendly first step; pull changes your current branch's history/worktree; push publishes your commits.

A tracking branch connects a local branch to an upstream remote branch so Git knows the default fetch/push relationship. Authentication is separate from Git history. HTTPS credential management or SSH keys allow Git to authenticate with a host; never paste tokens into command lines, commit them, or share them in screenshots.

## Worked example: reason before running

Before pushing, run `git status` and `git log --oneline --decorate --graph -8`. Fetch from origin, then inspect `git log HEAD..origin/main` to see commits present remotely but not locally. Only integrate after understanding whether your branch should merge or rebase. Push a feature branch with `git push -u origin feature/name` to set tracking.

## Guided investigation

Create a GitHub practice repository, clone it, make a local commit, and push. Then edit README on GitHub, fetch locally, inspect the new remote-tracking commit and integrate it. Capture `git remote -v`, `git branch -vv` and the final graph.

## Common mistakes and how to recover

Do not assume `pull` is harmless; it changes your branch. Do not force-push to a shared branch. Keep credentials out of URLs and shell history. If authentication fails, inspect the credential/SSH setup rather than embedding a token in a command.

## Why this matters in open-source engineering

Open-source work normally moves from a local feature branch to a remote fork, then to a pull request against the upstream project. Understanding remotes is the bridge between local Git and collaboration.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Git & GitHub Crash Course — freeCodeCamp](https://www.youtube.com/watch?v=mAFoROnOfHs)** — Watch 55:50–01:19:57 for push, fetch, pull and pull-request collaboration.
- **[Pro Git — Working with Remotes](https://git-scm.com/book/en/v2/Git-Basics-Working-with-Remotes)** — Review remote names, fetch, pull and push.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
