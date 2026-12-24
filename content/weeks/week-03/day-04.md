# Day 4 — Fork, clone, upstream and synchronise

## Learning targets
Use the fork-and-pull model; configure `origin` and `upstream`; keep a fork updated; understand where branches live.

## Lecture (25 min)

### 1. Fork versus clone
- **Fork:** creates a server-side copy under your account or organisation.
- **Clone:** downloads a repository to your computer.
- **Branch:** creates a separate line of work within a repository.

For open-source contributions, you usually fork the upstream project, clone your fork, and work on a branch.

### 2. The two-remote model
- `origin`: usually your fork, where you have push access.
- `upstream`: original project repository, where you usually have read access.

The names are conventions, not special Git keywords.

### 3. Typical setup
After creating a fork on GitHub:
```powershell
git clone https://github.com/YOUR-USERNAME/REPO.git
Set-Location REPO
git remote -v
git remote add upstream https://github.com/ORIGINAL-OWNER/REPO.git
git remote -v
```
Keep the upstream URL from the actual original repository. Do not copy placeholder text literally.

### 4. Sync main safely
```powershell
git switch main
git fetch upstream
git status
git merge upstream/main
git push origin main
```
Some projects use `master` or another default branch; inspect the repository and use its actual branch name. Rebase is another common strategy, but learn the project's documented workflow rather than improvising.

### 5. Work on a contribution branch
```powershell
git switch -c docs/clarify-installation
```
Do not work directly on `main` in your fork for each contribution. A clean main branch makes it easier to sync upstream and create focused branches.

## Demonstration (15 min)
Use the practice repository `octocat/Spoon-Knife`:
1. Fork it using GitHub's UI.
2. Clone your fork.
3. Add the original repository as `upstream`.
4. Inspect both remotes.
5. Fetch upstream.

Do not modify or push to the original repository.

## Guided practice (20 min)
Run:
```powershell
git remote -v
git fetch upstream
git branch -a
git log --oneline --decorate --graph --all -10
```
Explain which branches are local and which are remote-tracking references. If the original repository's default branch is not `main`, identify it and adapt the sync command.

## Independent challenge (15 min)
Create a local branch in your fork called `practice/repo-notes`. Add a file `learner-notes.md`, commit it, and push it to your fork:
```powershell
git add learner-notes.md
git commit -m "Add learner repository notes"
git push -u origin practice/repo-notes
```
Do not open a PR to the original project for this arbitrary practice note.

## Exit check (10 min)
1. What is the difference between fork and clone?
2. What do `origin` and `upstream` usually refer to?
3. Why should you keep your fork's main branch close to upstream?

## Evidence (5 min)
Save `git remote -v`, `git branch -a`, and a short explanation of your two-remote setup.

## Further reading
- GitHub Docs — Fork a repository: https://docs.github.com/en/get-started/quickstart/fork-a-repo
- GitHub Docs — Syncing a fork: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/syncing-a-fork
- GitHub Docs — Contributing to a project: https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-a-project
