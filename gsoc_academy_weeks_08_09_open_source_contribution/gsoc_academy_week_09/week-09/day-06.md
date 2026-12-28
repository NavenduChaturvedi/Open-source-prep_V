# Week 9, Day 6 — Git workflow and pull-request communication

**Global day:** 62  
**Session target:** 90 minutes  
**Goal:** Prepare a clean, focused contribution branch and write a professional pull request that helps maintainers review the change efficiently.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Git history is part of the contribution

A maintainer reviews not only the final files but also the story of the change. Keep work on a dedicated branch based on the intended upstream branch. Check the base branch and commit before editing. Stage specific files rather than blindly adding everything. Inspect the staged diff before committing.

A practical sequence:

```bash
git status
git switch -c fix/short-issue-description
# make focused changes and run checks
git diff
git status
git add path/to/source.py path/to/test_file.py
git diff --cached
git commit -m "Fix concise behaviour description"
```

Use a branch name that communicates scope. Commit messages should describe the change, not the emotional journey. Do not include credentials, local configuration or unrelated cleanup. If the project has a commit convention, follow it.

## 2. Fork, remotes and push

For a contribution to a repository where you do not have write access, fork it under your account and clone your fork. Keep the original project as `upstream` and your fork as `origin` (or use another clear naming convention). Verify remotes before pushing:

```bash
git remote -v
git branch -vv
git push -u origin fix/short-issue-description
```

Never push to a remote until you have checked its URL. Do not force-push shared work casually. If a rebase is required, understand the branch state and project expectations first.

## 3. Write a reviewable pull request

A strong PR description answers:
- What problem does this solve?
- Why is this the correct place to solve it?
- What changed and what deliberately did not change?
- How can a reviewer reproduce or verify it?
- Which tests and checks ran, with results?
- Which issue or discussion is related?
- Are there compatibility or migration notes?

Use the repository's PR template if present. Link an issue only when the relationship is real. Use closing keywords such as `Closes #123` only when the PR is intended to close that issue and project policy supports it. Do not claim a maintainer approved the change unless they did.

## 4. Communicate uncertainty professionally

If a decision is debatable, state the alternatives and ask a focused question. If a check could not run, say why. If the implementation is incomplete, use draft status where appropriate. Be respectful and concise. Do not demand review or repeatedly ping maintainers. Project norms vary; follow them.

## Practical PR lab

Prepare a contribution-ready branch and PR description. If you have permission and the project process allows it, push to your fork and create a draft PR. Otherwise, prepare the branch locally and save the PR body as a draft artifact. A simulated PR must be labelled simulated; do not claim it exists on GitHub.

**Acceptance criteria:** branch and remotes are correct, staged diff is reviewed, commits are focused, PR body includes problem/solution/tests, and issue references are accurate.

**Debugging challenge:** set an incorrect remote URL in a harmless local test repository (not your real project), inspect `git remote -v`, and correct it before pushing anything. Explain the safety check.

**Checkpoint:** what information would you include in a PR description that is not obvious from reading the diff?

## Assigned resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study codebase.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — follow project-specific contribution policy and developer workflow.
- [HTTPX documentation](https://www.python-httpx.org/) — official user-facing behaviour and API reference.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — platform workflow and issue/PR basics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — community practices and communication.
- [Git documentation](https://git-scm.com/docs) — reference for commands and concepts used in this lesson.

**Resource rule:** repository branches and docs evolve. Record the commit SHA used for source inspection and prefer the project's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one.

## Evidence to submit

- A concise artifact appropriate to this lesson (map, trace, test, report or PR draft).
- Exact repository commit SHA and commands used.
- At least one piece of direct evidence: test output, source path/symbol, Git diff or reproduction output.
- A short note separating observed facts, interpretations and unresolved questions.

## Reflection

1. What did you verify rather than assume?
2. What would a maintainer or another learner need to reproduce your result?
3. What remains uncertain, and what is the next smallest investigation?
