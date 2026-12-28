# Week 9, Day 6 — Git workflow and pull-request communication

**Global day:** 62  
**Session target:** 90 minutes  
**Goal:** Prepare a clean, focused contribution branch and write a professional pull request (or clearly labelled simulated PR) that helps maintainers understand and review the change efficiently.

## Learning objectives

By the end of this session, you can:

- Prepare a focused branch from the correct base and verify remotes before pushing.
- Inspect staged content and craft commits/messages that explain scope and intent.
- Write a PR description covering problem, motivation, implementation, validation, risks and related work.
- Use issue references and closing keywords accurately without claiming unverified relationships.
- Communicate limitations and uncertainty respectfully, and choose draft/local simulation when publication is not appropriate.
- Follow repository-specific PR templates and contribution policy.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study Git history review, remote safety and PR communication scenarios. |
| Exercise | 45 | Prepare the branch/commit evidence and draft the PR body; publish only if allowed. |
| Review | 15 | Audit links, claims and diff against the PR description; complete the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Base branch:** the branch your change is based on and will be compared against, usually the repository's default branch unless told otherwise.
- **Fork:** your own copy of a repository where you can push branches without write access to the upstream project.
- **Remote:** a named URL for another repository copy, commonly `origin` (your fork) and `upstream` (the original project).
- **Staging area:** the index containing exactly what will be committed next.
- **Focused commit:** a commit containing one coherent, explainable change set.
- **Draft pull request:** a PR explicitly marked not ready for final review while work or checks continue.
- **Closing keyword:** wording such as `Closes #123` that can automatically close an issue when a PR is merged; use only when accurate.
- **PR description:** the handoff explaining what, why, how, evidence and limitations.
- **Simulated PR:** a locally prepared PR draft that was not submitted to GitHub; must be labelled as simulated.

## 1. Git history is part of the contribution

A maintainer reviews not only final files but also the story of the change. Keep work on a dedicated branch based on the intended upstream branch. Check the base branch and commit before editing. Stage specific files rather than blindly adding everything. Inspect the staged diff before committing.

A practical sequence for a real contribution or a local Git simulation:

```bash
git status
git switch -c fix/follow-redirects-flag
# make focused changes and run checks
git diff
git status
git add contribution/lab/redirect_helper.py contribution/lab/tests/test_redirect_helper.py
git diff --cached
git commit -m "Fix follow_redirects handling in redirect helper"
```

For a real HTTPX fork, branch names and commit conventions should follow project guidance and nearby history. Before creating the branch, update your base only if the project expects it and you understand the impact; do not rebase or force-push shared work casually.

Useful commands are only part of the skill. The scenario decisions matter more:

- **You accidentally edited a generated file:** unstage/restore it, rerun checks if needed, and keep the commit limited to source/tests/docs.
- **Your branch is based on stale work:** inspect upstream state and project guidance before rebasing; avoid rewriting commits someone else is already reviewing without coordination.
- **You have two unrelated fixes:** split into separate branches/PRs unless maintainers asked for one combined change.
- **Your commit message says “fix stuff”:** replace it with a concise statement of behaviour changed, e.g. `Pass follow_redirects through to client.get`, while following project commit style.

Do not include credentials, local configuration or unrelated cleanup. If the project has a commit convention (DCO sign-off, message prefixes, changelog entries), follow it.

## 2. Fork, remotes and push safety

For a repository where you do not have write access, fork it under your account and clone your fork. Keep the original project as `upstream` and your fork as `origin` (or another clear naming convention). Verify remotes before pushing:

```bash
git remote -v
git branch -vv
git status --short
git push -u origin fix/follow-redirects-flag
```

Example remote setup for a real fork:

```bash
git clone https://github.com/YOUR-USERNAME/httpx
cd httpx
git remote add upstream https://github.com/encode/httpx
git remote -v
```

Never push to a remote until you have checked its URL and branch. Do not push a local simulation lab to the HTTPX repository or any public project. If you are not submitting the change, stop after the local commit/PR draft. Do not force-push shared work casually; understand branch state and project expectations first.

## 3. Write a reviewable pull request

A strong PR description answers:

- What problem does this solve, and who experiences it?
- Why is this the correct place and approach to solve it?
- What changed, and what deliberately did not change?
- How can a reviewer reproduce or verify it?
- Which exact tests/checks ran, with results and any skipped/blocked checks?
- Which issue or discussion is related, if any?
- Are there compatibility, security or migration notes, and unresolved limitations?

Use the repository's PR template if present. At the curriculum snapshot, HTTPX has `.github/PULL_REQUEST_TEMPLATE.md`; read and follow its current checklist and scope statement. Your written description should reflect actual evidence from Days 2–5, not a generic claim that “tests pass”.

For the local simulation, create `contribution/pull-request.md` clearly starting with:

```markdown
> **SIMULATED PULL REQUEST — NOT SUBMITTED TO GITHUB**
> Repository context: local contribution simulation using HTTPX 0.29.0
> Base/commit: <your workspace baseline>
> Branch: fix/follow-redirects-flag
```

Then complete the template sections:

```markdown
## Summary
`fetch()` ignored its documented `follow_redirects` argument and returned
the initial redirect response even when callers asked to follow redirects.

## Motivation
The helper promises `follow_redirects=True` by default and allows callers to
opt out with `False`. Passing the flag through restores the documented contract.

## Implementation
- Pass `follow_redirects=follow_redirects` to `client.get()` in
  `contribution/lab/redirect_helper.py`.
- Did not change unrelated client configuration or other helper functions.

## Testing
- Regression tests cover `follow_redirects=True` and `False` with a
  deterministic `MockTransport` handler.
- `python -m pytest contribution/lab/tests/test_redirect_helper.py -q` — pass.
- Minimal reproduction now returns status 200 at `/target` with history `[302]`.
- Not a change to HTTPX itself; simulation only.

## Risks / limitations
Redirect loops and other HTTPX flags were not part of this local lab.

## Related issue
None — controlled local simulation; no public issue or PR was created.
```

For a real candidate, replace placeholder context with the actual issue/discussion link only if the relationship is real. Use closing keywords such as `Closes #123` only when the PR fully resolves that issue and project conventions allow it. Do not write `Closes #123` for a vaguely related issue or to claim work not approved. Do not claim a maintainer approved, requested or merged anything unless it actually happened.

## 4. Communicate uncertainty professionally

If a decision is debatable, state the alternatives and ask a focused question. If a check could not run, say why. If the implementation is incomplete or depends on feedback, use draft status where appropriate. Be respectful and concise. Do not demand review or repeatedly ping maintainers. Project norms vary; follow them.

Examples of constructive wording:

- Instead of “Tests pass, please merge”: “The focused redirect tests pass. I could not run the full Windows suite because ports 8000/8001 were occupied; I can rerun once they are free if that check is required.”
- Instead of “I wasn't sure how to do this”: “I chose to pass `follow_redirects` on `client.get()` rather than configure it on the client because the helper serves one request and the call site makes the policy explicit. I am open to moving it to client construction if that better matches the helper's intended design.”
- Instead of arguing defensively: “Thanks — I understand the request to cover `follow_redirects=False` as a regression. I added that test in commit `<sha>` and reran the focused suite.”

If you are on the real candidate track and decide to push/open a PR, only do so when current policy and maintainer guidance allow it. Creating the branch and PR body locally is always a valid completion deliverable for this academy. Never imply a simulated PR exists on GitHub.

## 5. Common mistakes and debugging

- **Blind `git add .`** can include venv, caches, secrets, screenshots or unrelated files. Stage explicit paths and inspect `git diff --cached`.
- **Pushing to the wrong remote.** Verify `git remote -v` and branch tracking before pushing; never publish a simulation.
- **Generic PR body.** “Fixed bug” gives reviewers no context or verification path.
- **Unverified claims.** Do not say “all tests pass” if only one ran; do not invent issue numbers, approvals or merge status.
- **Unrelated commits in one PR.** Separate independent changes unless maintainers asked otherwise.
- **Force-pushing without coordination.** Rewrites shared review history. Follow project norms.
- **Overwriting project templates.** Fill the existing template structure rather than replacing it with a personal essay.
- **Stale PR after code changes.** If you revise code, rerun affected checks and update the description/evidence.

**Debugging challenge:** in a harmless temporary local repository (never your actual project remote), add an incorrect remote URL, inspect `git remote -v`, and correct it before pushing anything. Record the safety check you would perform before any real push. Alternatively, simulate catching a staged unwanted file with `git status --short` and `git diff --cached`, unstage it, and verify the final commit contains only intended paths.

**Checkpoint:** what information would you include in a PR description that is not obvious from reading the diff? Give at least four examples from your draft.

## 6. Practical task: prepare the branch and PR draft

### Step 1 — Audit branch state and remotes

For the real-candidate track, verify your fork/remotes, base branch commit, branch name and changed files. For the local simulation, initialise or use a local Git workspace for `contribution/` if not already done; record the baseline commit and current branch. Never push simulation work to a public remote.

### Step 2 — Stage and commit carefully

Stage only intended source, test and documentation files. Review `git diff --cached`, run `git diff --cached --check`, and make one or more focused commits with clear messages. If your repo/workspace has no Git history yet, record the file diff/hashes as an equivalent audit trail and explain why.

### Step 3 — Draft the PR body

Create `contribution/pull-request.md` using the repository's PR template if present, or the structure above for simulation. Include problem, motivation, implementation, exact test/validation evidence (referencing the validation table honestly), risks/limitations and accurate related-work statements. Mark simulation clearly if applicable.

### Step 4 — Decide publish vs local

For the real-candidate track, check current contribution policy and maintainer guidance. Only push/open a PR if that is appropriate and explicitly part of your chosen real track; otherwise keep the branch/draft local. For simulation, do not run any public push/PR create command. Record your decision and rationale in `contribution/pull-request.md` or the repair log.

### Step 5 — Verify claims

Cross-check every statement in the PR body against your actual diff, commands, outputs and issue status. Fix overstatements. Save final `git log --oneline -n 3`/diff stat or equivalent evidence under `contribution/evidence/`.

## Acceptance criteria

- [ ] Branch is focused and based on the correct documented base, or the local-only limitation is explained.
- [ ] Remotes and branch tracking were verified before any push; no simulation content is pushed.
- [ ] Staged content was inspected; commit(s) contain only intended files with clear messages.
- [ ] PR body follows the project template or a clear equivalent and includes problem, motivation, implementation, tests, and risks/limitations.
- [ ] All validation claims match `test-evidence.md`; skipped/blocked checks are labelled honestly.
- [ ] Issue/discussion links and closing keywords are accurate; no unverified approval, submission or merge is claimed.
- [ ] Simulated PR is explicitly labelled; real PR is created only if policy/guidance permit.
- [ ] Tone is concise, respectful and gives reviewers enough context to verify the change.

## Deliverables

- Focused branch/commit evidence (or local Git audit trail) with staged-diff inspection.
- `contribution/pull-request.md` — completed PR body following template or simulation format.
- Updated `contribution/test-evidence.md` if checks were rerun.
- Optional published PR only if the real-candidate track and policy justify it; otherwise evidence that publication was intentionally not performed.
- Written checkpoint answer.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — current process and PR expectations.
- [HTTPX pull-request template](https://github.com/encode/httpx/blob/master/.github/PULL_REQUEST_TEMPLATE.md) — checklist and scope context.
- [HTTPX issues](https://github.com/encode/httpx/issues) — verify related issue status.
- [HTTPX pull requests](https://github.com/encode/httpx/pulls) — examples of real review context and project norms.
- [Git documentation](https://git-scm.com/docs) — branch, remote, status, diff and commit references.
- [GitHub: Creating a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request) — fork/branch/PR mechanics.
- [GitHub: About pull requests](https://docs.github.com/en/pull-requests) — PR concepts and workflows.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — communication and contributor etiquette.
- [GitHub Forks and Pull Requests — Step by Step](https://www.youtube.com/watch?v=a_FLqX3vGR4) — optional video walkthrough.
- [How to create a pull request in 4 min](https://www.youtube.com/watch?v=nCKdihvneS0) — optional concise video overview.
- [Git & GitHub Crash Course for Beginners](https://www.youtube.com/watch?v=mAFoROnOfHs) — optional Git/GitHub refresher.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- Branch/commit evidence and staged-diff checks.
- `contribution/pull-request.md`.
- Publication decision/rationale and updated validation evidence.
- Checkpoint answer.

## Reflection

1. Which detail in your PR body is most important to a reviewer yet invisible in the diff?
2. How did you ensure no unverified issue link, submission claim or check result slipped into the description?
3. What would you change if a reviewer asked you to split the change or clarify design trade-offs?
