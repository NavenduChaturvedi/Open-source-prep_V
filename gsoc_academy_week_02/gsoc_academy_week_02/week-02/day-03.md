# Day 3 — Inspect changes, read history, ignore noise

## Learning targets
Use diffs and history to understand a project; create `.gitignore` rules; distinguish ignored files from already tracked files.

## Lecture (25 min)

### 1. Diffs answer “what changed?”
```powershell
git diff
git diff --staged
git diff HEAD
```
- `git diff`: working-tree changes not staged.
- `git diff --staged`: staged changes compared with the current commit.
- `git diff HEAD`: all tracked working-tree changes compared with the current commit, including staged and unstaged changes.

Read a diff carefully: `+` lines were added and `-` lines removed. A diff is evidence, not merely decoration.

### 2. History
```powershell
git log --oneline
git log --oneline --decorate --graph --all
git show <commit-id>
git show --stat <commit-id>
```
A commit ID (hash) identifies a commit. You usually need only enough leading characters to identify it uniquely in that repository.

### 3. `.gitignore`
A `.gitignore` file tells Git which **untracked** files to ignore. Typical examples include Python bytecode, virtual environments, local environment files, build output, and editor noise.

Example:
```gitignore
__pycache__/
*.py[cod]
.venv/
.env
dist/
build/
```
Important: adding a path to `.gitignore` does not stop tracking a file that was already committed. Avoid committing secrets in the first place. If a secret was committed, removing it in a later commit does not erase it from history; rotate/revoke it.

### 4. Inspect before you act
When you cannot explain a diff, do not stage it. When you cannot explain a commit, inspect it with `git show`.

## Demonstration (15 min)
```powershell
Set-Location "$HOME\git-week-02-lab"
git log --oneline --decorate
git show --stat HEAD
```
Create `.gitignore`, add the patterns above, and create a harmless test file inside `.venv` (or another ignored folder). Check:
```powershell
git status --short
git check-ignore -v .venv/example.txt
```
Do not put real credentials in the lab.

## Guided practice (20 min)
1. Edit `commands.md` and make one staged change.
2. Make another unstaged change in `concepts.md`.
3. Run `git status`, `git diff`, and `git diff --staged`.
4. Explain which change would enter the next commit.
5. Add `.gitignore`, inspect it, and commit it.

## Independent challenge (15 min)
Create a file named `scratch.tmp` and add `*.tmp` to `.gitignore`. Confirm it is ignored. Then create a file `notes.tmp` and confirm that it is also ignored. Use `git check-ignore -v notes.tmp` to identify the rule.

## Exit check (10 min)
1. Does `.gitignore` untrack files already committed?
2. Which command shows the contents of a specific commit?
3. What does `git diff --staged` compare?

## Evidence (5 min)
Save a screenshot or transcript of the graph log, one diff, and `git check-ignore -v notes.tmp`.

## Further reading
- Pro Git, 2.3 Viewing the Commit History: https://git-scm.com/book/en/v2/Git-Basics-Viewing-the-Commit-History
- Pro Git, 2.2 Ignoring Files: https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository
- GitHub Docs — Ignoring files: https://docs.github.com/en/get-started/git-basics/ignoring-files
