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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A **fork** is a server-side copy of another GitHub repository under your account or organisation. A **clone** is a local copy of a Git repository on your computer. You often fork first, then clone your fork. Forking gives you a place to push changes when you do not have write permission to the original project; cloning gives you a local working copy.

A common fork workflow has two remotes. `origin` points to your fork, where you can push. `upstream` points to the original project, where you fetch updates. This naming is convention, not magic. Verify with `git remote -v`. Keep your fork's default branch reasonably aligned with upstream, and create feature branches from an up-to-date base.

Syncing safely: fetch upstream, switch to your local default branch, integrate upstream's default branch using the project's recommended merge/rebase strategy, then push the updated branch to origin. Avoid doing feature work directly on your fork's default branch.

## Worked example: reason before running

After forking `owner/project` on GitHub, clone `https://github.com/YOUR-USER/project.git`. Add the original with `git remote add upstream https://github.com/OWNER/project.git`. Run `git remote -v`. Now origin and upstream should show different repository URLs. Fetch upstream and inspect `upstream/main` before syncing.

## Guided investigation

Use a repository you own or a designated practice repository. Fork it, clone your fork, add upstream, create `practice/repo-notes`, make a harmless change, push to origin and verify the branch appears on GitHub. Record the remote URLs and branch tracking state.

## Common mistakes and how to recover

Do not push to upstream unless you have explicit write permission. Do not confuse a fork with a clone. Do not sync by blindly resetting a branch that contains your own commits. Inspect the graph and preserve local work first.

## Why this matters in open-source engineering

This is the standard collaboration model for many open-source contributions: contributors push to their forks, then propose changes to the upstream repository through a PR.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Contributing to Open Source — James Pearce / freeCodeCamp](https://www.youtube.com/watch?v=mklEhT_RLos)** — Use the project workflow and codebase sections; practise fork, clone, upstream and sync in a test repository.
- **[Fork a repository](https://docs.github.com/en/get-started/quickstart/fork-a-repo)** — Follow the documented fork workflow.
- **[Syncing a fork](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/syncing-a-fork)** — Learn to keep your fork current.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
