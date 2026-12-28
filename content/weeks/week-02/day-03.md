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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A diff is a comparison between two states. Git uses added and removed lines to show how text differs. `git diff` compares working-tree changes against the index; `git diff --staged` compares the index against the last commit. `git log` shows history, and `git show <commit>` inspects one commit and its patch.

History is not merely a diary. It answers questions such as: when did this behaviour change, which files were involved, and what was the author's stated intent? A readable history makes debugging easier. `git log --oneline --graph --decorate --all` gives a compact view of branches and commits. A commit hash identifies a specific object; short hashes are usually enough for local inspection.

`.gitignore` tells Git which untracked paths to ignore. It does not remove a file that is already tracked. If a secret was committed, adding it to `.gitignore` later does not erase it from history; rotate the secret and follow the project's incident procedure.

## Worked example: reason before running

Create `debug.log`, `__pycache__/`, and `.env.example`. Add suitable ignore patterns for generated logs and Python cache, but keep `.env.example` because it documents required variable names without real secrets. Run `git status --ignored` to inspect ignored paths. If a file is already tracked, understand that ignore rules alone will not untrack it.

## Guided investigation

Make two commits, change a line in the second, and inspect `git diff`, `git diff --staged`, `git log --oneline`, and `git show HEAD`. Create a `.gitignore`, test it with a generated file, and explain why the example environment file remains visible.

## Common mistakes and how to recover

Do not confuse “ignored” with “deleted” or “secure”. Ignored files can still be present on disk. Never commit real credentials. Do not rewrite history on a shared branch without agreement. Use `git diff` before committing and before proposing a PR.

## Why this matters in open-source engineering

When a maintainer asks “what changed?”, a clean diff and meaningful commit history are the evidence. When a bug appears, history helps narrow down when the behaviour entered the project.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Git & GitHub Crash Course — freeCodeCamp](https://www.youtube.com/watch?v=mAFoROnOfHs)** — Watch 35:32–40:58 and 54:26–55:50 for history, diffs and tracked/untracked state.
- **[gitignore reference](https://git-scm.com/docs/gitignore)** — Learn ignore patterns and why already-tracked files are not automatically untracked.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
