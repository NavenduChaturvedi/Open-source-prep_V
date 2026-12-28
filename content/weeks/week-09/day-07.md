# Week 9, Day 7 — Maintainer review simulation and contribution dossier

**Global day:** 63  
**Session target:** 90 minutes  
**Goal:** Respond to review feedback professionally, refine the patch with traceable evidence, and assemble a complete, honest contribution dossier from issue triage through PR readiness.

## Learning objectives

By the end of this session, you can:

- Read review comments as information about project expectations and risk, not a personal verdict.
- Classify feedback by type and respond with evidence, changes or focused clarifying questions.
- Make review revisions traceable with updated diffs and rerun checks.
- Distinguish real maintainer feedback from peer/simulated review and label each honestly.
- Describe possible PR outcomes and handle them professionally.
- Assemble a coherent contribution dossier and retrospective that links every claim to evidence.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study review response patterns, revision traceability and dossier standards. |
| Exercise | 30 | Conduct a peer/simulated review, respond, revise and rerun checks. |
| Review | 15 | Finalise the contribution dossier, reflection and acceptance criteria. |
| Quiz assessment | 15 | Complete the Week 9 review quiz through the separate assessment activity. |

The four activities total 90 minutes and map to the `lesson`, `exercise`, `review` and `quiz` items in `week.json`; the quiz is completed through the separate Week 9 assessment after the dossier review.

## Key terminology

- **Review comment:** feedback or question from a reviewer about correctness, design, tests, style, scope or documentation.
- **Review classification:** grouping comments by intent (correctness, scope, style, tests, compatibility, docs, maintainability, question) so each gets an appropriate response.
- **Traceable revision:** a change linked to the review comment that prompted it, with affected files and rerun validation.
- **Resolved vs addressed:** a conversation should be resolved only when the concern is handled or explicitly answered; do not mark unaddressed concerns resolved.
- **Draft PR:** a PR marked not ready for final review; appropriate when work is incomplete or awaiting design direction.
- **Contribution dossier:** the complete evidence package from triage to PR draft/review, including honest status of real vs simulated actions.
- **Maintainer outcome:** merged, revised, closed without merge, redirected to discussion/issue, or waiting; none alone defines your worth as a developer.
- **Retrospective:** structured reflection on what to repeat, change and investigate next time.

## 1. Review is collaboration, not a verdict on you

A pull request is a proposal. Reviewers may request a different design, more tests, clearer naming, documentation or no change at all. Treat feedback as information about project expectations and user risk. Do not interpret a requested revision as a personal attack, and do not accept every suggestion without understanding it. Technical disagreement is appropriate when it is evidence-based and respectful.

Read each comment carefully and classify it:

| Comment type | Typical concern | Good response pattern |
| --- | --- | --- |
| Correctness | Bug, wrong branch, compatibility break. | Acknowledge, reproduce, fix, add/update test, cite result. |
| Missing tests | Untested companion behaviour or edge case. | Add focused test; show red/green or relevant passing evidence. |
| Scope / design | Alternative approach, unnecessary refactor, broader impact. | Compare trade-offs with evidence; adjust or explain clearly; ask if decision belongs to maintainers. |
| Style / maintainability | Naming, duplication, conventions. | Align with local conventions unless there is a concrete reason not to. |
| Documentation | Missing user-facing note or inaccurate example. | Update docs consistently; cite files. |
| Vague concern | “This needs to be safer” or “Can you make this cleaner?” | Ask a focused clarifying question with candidate interpretations and evidence needed. |

For each comment, decide: **address**, **discuss with evidence** or **ask for clarification**. Reply with the change made, the evidence, or a concise explanation. If ambiguous, ask what outcome the reviewer expects rather than guessing.

## 2. Make review revisions traceable

For each requested change, record the comment, action, affected files and validation. Keep history understandable. If you update a commit or push a new revision, explain the important difference. Do not resolve a conversation you have not addressed unless project norms say otherwise.

For the controlled local simulation, a peer or instructor can play reviewer. Clearly label their comments as **SIMULATED REVIEW**. Example simulated feedback and responses:

| Simulated comment | Response/action | Evidence |
| --- | --- | --- |
| “The helper still returns 302 when I ask it to follow redirects.” | Fixed `fetch()` to pass `follow_redirects` into `client.get()`. | Diff and `regression-red.txt` → post-fix test output. |
| “Please make sure `follow_redirects=False` still returns the 302 rather than forcing redirects.” | Added/kept the opt-out regression test in the same focused test module. | Focused pytest output showing both cases pass. |
| “Why not set `follow_redirects` on the client constructor instead?” | Explained this helper serves one request and passing on `get()` keeps policy explicit at the call site; both satisfy contract. Open to maintainer preference. | `change-summary.md` alternatives section. |
| “This needs to be safer.” | Asked a clarifying question: do you mean redirect-loop handling, auth-header stripping on cross-domain redirect, or something else? Listed tests/evidence needed before changing code. | Review response note. |
| “Please also refactor the unrelated URL helper.” | Explained scope boundary: not needed for issue contract; proposed separate discussion/PR if valuable. | Scope note and linked issue evidence. |

If a real maintainer responds on a real PR, quote only a short relevant excerpt and follow the actual request. Do not fabricate comments, approvals or conversations.

## 3. Understand possible outcomes

A PR may be:

- **merged** after review;
- **revised** with further comments and iterations;
- **closed without merge** because of design, timing, scope or another solution;
- **redirected** into a discussion or issue first;
- **left waiting** because maintainers are busy or priorities differ.

None of these alone measures your worth as a developer. A contribution can still be valuable if it produces a clearer issue, improved reproduction, test, documentation or decision. Respect maintainers' time and project priorities. Do not demand review, spam pings or argue for a merge.

If your change is rejected or deferred, capture the reason and any evidence; update your retrospective. If maintainers ask for changes that expand scope, discuss whether to split follow-up work rather than silently expanding the patch.

## 4. Assemble the final contribution dossier

For either track (real candidate or labelled local simulation), assemble:

1. **Issue/discussion selection memo** and current project-policy check.
2. **Base commit SHA and branch details** plus environment summary.
3. **Minimal reproduction** and expected/actual behaviour with acceptance criteria.
4. **Regression test** and evidence it failed before the fix for the intended reason.
5. **Implementation summary** and root-cause explanation with alternatives considered.
6. **Validation table** with exact commands and honest outcomes (pass/fail/skipped/blocked).
7. **Final diff summary and commit history** (or local file diff/hash trail for simulation).
8. **PR description** or clearly labelled simulated PR, with accurate links/references.
9. **Review comments, responses and follow-up changes** (real or clearly labelled simulated/peer).
10. **Retrospective** — what you would repeat, change and investigate next time.

Everything should tell one coherent story from issue selection to proposed contribution. If any step was simulated, say so. If a step was skipped (for example full test suite blocked by ports), keep the honest limit visible rather than hiding it.

## 5. Common mistakes and debugging

- **Taking review personally.** Focus on the behaviour, risk and evidence, not ego.
- **Blindly accepting every suggestion.** Understand the request; verify it improves correctness/scope. Disagree with evidence and respect.
- **Silently changing unrelated code.** Address only relevant scope or discuss follow-ups.
- **Marking conversations resolved without changes or answers.** Track each comment.
- **Fabricating maintainer feedback or approval.** Use clearly labelled peer/simulated review if no real maintainer responded.
- **Overstating validation or submission.** Keep labels like pass, skipped, blocked, simulated, not submitted accurate.
- **Dossier with broken links/evidence.** Ensure file paths, commit SHAs, test names and command outputs match the final state.
- **Hiding rejection.** A documented decision not to proceed is valid learning and often better than a careless PR.

**Debugging challenge:** receive or invent a deliberately vague simulated review comment such as “this needs to be safer”. Write the clarifying question you would ask and list at least three pieces of evidence or scope clarification needed before changing code. Record this in `contribution/review.md`.

**Checkpoint:** what did you learn about the difference between writing code for yourself and changing a project maintained by other people? Cite specific evidence from your dossier.

## 6. Practical task: review, revise and finalise the dossier

### Step 1 — Conduct a review

Ask a peer/instructor to review your branch/diff and dossier using the PR template and validation evidence, or perform a structured self-review and label it clearly as **SIMULATED/PEER REVIEW**. Ask the reviewer for at least one correctness concern, one maintainability/scope concern and one missing-test/validation concern. Record each comment in `contribution/review.md`.

### Step 2 — Classify and respond

Classify every comment by type. For each, decide address / discuss with evidence / ask clarification. Write the planned response. If a comment requests a code or test change, make the focused revision. If you disagree, record your evidence-based reasoning and offer an alternative. If vague, write the focused clarifying question.

### Step 3 — Rerun affected checks

After revisions, rerun the regression test, reproduction and affected validation checks. Update `contribution/test-evidence.md`, `contribution/change-summary.md` and `contribution/pull-request.md` so evidence matches the final diff. Record exact commands/results and any skipped/blocked checks. For the local simulation, a reproducible command bundle is:

```powershell
.\.venv\Scripts\python.exe -m pytest contribution/lab/tests/test_redirect_helper.py -q
.\.venv\Scripts\python.exe -m contribution.evidence.repro_redirect
git diff --check
git diff --stat
git diff | Out-File -Encoding utf8 contribution/evidence/final.diff
```

Adapt paths/track for a real candidate, and paste only the trimmed results and exit status you actually observed into the validation table.

### Step 4 — Finalise the dossier

Ensure the dossier contains all ten elements from section 4. Create or update `contribution/dossier.md` as an index linking the artefacts and summarizing status, or assemble the complete document if your workspace requires one. Include a final diff summary and honest status (for example `LOCAL SIMULATION — NOT SUBMITTED` or real PR URL/status if genuinely created). Do not claim a merge or maintainer approval unless it actually occurred.

### Step 5 — Retrospective and cleanup

In `contribution/retrospective.md`, answer:

1. What did I verify rather than assume?
2. Where did I nearly over-scope or overstate evidence?
3. Which review comment changed my thinking, and why?
4. What would I do differently on the next contribution?
5. What is my next safe learning step (without committing to unapproved work)?

Run `git status --short` and `git diff --check`; remove temporary diagnostics, caches and secrets from tracked/shared artefacts. Confirm simulation labels are present wherever required.

## Acceptance criteria

- [ ] At least one correctness, one maintainability/scope and one missing-test/validation review comment are recorded and clearly labelled real, peer or simulated.
- [ ] Every comment is classified and answered with a change, evidence-based response or focused clarifying question.
- [ ] Code/test revisions prompted by review are traceable and affected checks were rerun.
- [ ] The dossier contains all ten required elements and tells a coherent story from triage to PR status.
- [ ] Real vs simulated actions, checks run/skipped and submission status are unambiguous.
- [ ] No unverified issue link, maintainer approval, merge claim or fabricated feedback appears.
- [ ] The final diff/evidence match the final files; no secrets or diagnostics remain.
- [ ] Retrospective identifies concrete lessons and next steps.

## Deliverables

- `contribution/dossier.md` — integrated contribution dossier or index with final status.
- Updated `contribution/issue-assessment.md`, `reproduction.md`, `change-summary.md`, `test-evidence.md`, `pull-request.md`, `review.md`.
- `contribution/evidence/` — red/green outputs, final diff, validation excerpts and review revision evidence.
- `contribution/retrospective.md` — structured reflection.
- Written checkpoint answer.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — current contribution process and expectations.
- [HTTPX pull-request template](https://github.com/encode/httpx/blob/master/.github/PULL_REQUEST_TEMPLATE.md) — review checklist and scope notes.
- [HTTPX issues](https://github.com/encode/httpx/issues) and [discussions](https://github.com/encode/httpx/discussions) — check current project conversations.
- [HTTPX pull requests](https://github.com/encode/httpx/pulls) — examples of real review practice.
- [GitHub: Reviewing changes](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests) — review mechanics and conversations.
- [GitHub: About pull requests](https://docs.github.com/en/pull-requests) — PR lifecycle and outcomes.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — community norms and handling feedback.
- [Git documentation](https://git-scm.com/docs) — revision, diff and history references.
- [pytest documentation](https://docs.pytest.org/en/stable/) — rerunning focused checks after revisions.
- [Complete Guide to Open Source - How to Contribute](https://www.youtube.com/watch?v=yzeVMecydCE) — optional video on contribution mindset and process.
- [How to create a pull request in 4 min](https://www.youtube.com/watch?v=nCKdihvneS0) — optional PR mechanics refresher.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- Complete contribution dossier and supporting artefacts.
- Review comments, responses, revision evidence and rerun check outputs.
- Retrospective and checkpoint answer.
- Final status statement clearly distinguishing real contribution activity from local simulation.

## Reflection

1. What did the review process teach you about maintainer expectations beyond code correctness?
2. Which part of your evidence was strongest, and which needs more work before a real contribution?
3. What will you do differently at the start of your next issue investigation?
