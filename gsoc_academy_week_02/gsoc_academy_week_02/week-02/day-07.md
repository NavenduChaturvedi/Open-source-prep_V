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
