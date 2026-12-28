# Week 9, Day 1 — Issue triage: choose a contribution that fits the project

**Global day:** 57  
**Session target:** 90 minutes  
**Goal:** Select a bounded, current contribution opportunity by reading project policy, issue history, scope and maintainer expectations — or decide to ask first or defer with evidence.

## Learning objectives

By the end of this session, you can:

- Explain why a `good first issue` label is a discovery hint, not permission or a guarantee.
- Find and apply the repository's current contribution policy before claiming work.
- Triage an issue across clarity, reproducibility, scope, risk and maintainer alignment.
- Read issue conversations, linked discussions/PRs and closed issues to detect duplicates, stale reports and prior decisions.
- Write an issue decision memo with an explicit decision: `proceed`, `ask first` or `defer`.
- Recognise when the correct deliverable is a focused inquiry rather than a pull request.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study triage dimensions, HTTPX policy signals and decision-memo standards. |
| Exercise | 45 | Inspect candidate issues/discussions and write the triage memo. |
| Review | 15 | Defend your decision against the checkpoint and acceptance criteria. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Triage:** assessing a report's clarity, validity, duplication, scope, risk and fit before deciding what to do.
- **Issue:** a tracked problem or proposal in a project's issue tracker; it may be bug, documentation, enhancement or task.
- **Discussion:** a less formal conversation space many projects use to explore potential issues or ideas before creating tracked work.
- **Duplicate:** a report already covered by an open or closed issue/discussion/PR.
- **Linked work:** related issues, pull requests, commits or branch activity that affect whether a task is already handled.
- **Scope:** the boundary of behaviour, files and tests a change should affect.
- **Maintainer alignment:** whether the proposed work fits current project direction, priorities and contribution policy.
- **Decision memo:** a short evidence table ending in `proceed`, `ask first` or `defer`, with missing information and next safe step.
- **Assignment/claim:** explicit confirmation that a contributor is expected to handle a task. Silence or a label is not assignment.

## 1. The best first issue is not necessarily the easiest-looking one

A `good first issue` label is an invitation to investigate, not a promise that the task is simple, available or appropriate for you. A one-line change can touch a subtle public contract; a documentation fix can require understanding complex behaviour. The real question is whether you can explain the problem, reproduce or verify it, estimate scope and follow the project's contribution process.

HTTPX is the case study for this week. At the curriculum snapshot on **2026-12-28** (commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20`), its `docs/contributing.md` says:

- contributions should generally start with a discussion;
- possible bugs may be raised as a “Potential Issue” discussion and feature requests as an “Ideas” discussion;
- maintainers decide whether a discussion becomes an issue or whether a pull request is appropriate;
- bug reports should include OS, Python version, installed dependencies, a code snippet and traceback, reduced to the simplest case.

The pull-request template at the same snapshot also states that HTTPX is in **low-level maintenance** and feature work is focused on `encode/hip`. Re-read both files in your checkout and check current issues/discussions; policies and maintainer priorities change.

Therefore, do not assume every open issue should immediately become a pull request. Start by checking what the project asks for.

## 2. Triage across five dimensions

Assess each candidate with a consistent rubric:

| Dimension | Question | Strong signal | Weak/risky signal |
| --- | --- | --- | --- |
| **Clarity** | Is expected behaviour stated and supported? | Concrete input/output plus docs/test/contract. | Vague complaint or conflicting expectations. |
| **Reproducibility** | Can you demonstrate it locally? | Minimal script/test reproduces on current commit. | Depends on private service or cannot be triggered. |
| **Scope** | Can you bound files, tests and contract? | Narrow behaviour, identifiable modules and tests. | Touches many layers or requires protocol redesign. |
| **Risk** | What could break or be controversial? | Low compatibility/security impact. | Auth, redirects, HTTP/2, public API defaults, broad callers. |
| **Alignment** | Does current policy/direction support it? | Maintainer asked for help, contribution guide permits it, no active duplicate. | Discussion-first required, feature area frozen, maintainer said no. |

A useful first contribution usually has a narrow behavioural change, a testable acceptance condition and a clear maintainer signal. Avoid choosing an issue solely because it has no comments; it may be stale, unclear or ignored for a reason.

## 3. Read the conversation, not just the title

For every candidate, inspect:

1. **Opening report:** exact behaviour, environment, reproduction, expected/actual.
2. **All comments:** maintainer questions, decisions, workarounds, scope changes.
3. **Labels and assignees:** helpful clues, not proof of availability.
4. **Linked issues/PRs/discussions:** duplicate or already-fixed reports, design decisions.
5. **Current source and tests:** does the reported behaviour still exist on the current commit?
6. **Recent activity/date:** old reports may be fixed, obsolete or reopened.

Use GitHub search and filters to find related items:

```text
repo:encode/httpx is:issue is:open follow_redirects
repo:encode/httpx is:issue is:closed follow_redirects
repo:encode/httpx is:pr is:merged follow_redirects
repo:encode/httpx is:discussion follow_redirects
```

Also use the repository's own labels and search syntax in the GitHub UI. Do not rely on a single keyword; search synonyms and API names. If an issue is old, verify it against the current branch and tests before treating it as live work.

## 4. Worked triage scenarios (controlled examples)

The following scenarios are illustrative, not claims about current HTTPX issues. Practise writing the decision and next step.

| Scenario | Evidence observed | Triage | Decision and next step |
| --- | --- | --- | --- |
| A: Recent report with a minimal repro, clear expected behaviour from docs, maintainers ask for a focused test/fix, no linked PR. | Reproduces on current commit; scope one client path; policy allows follow-up. | Clarity 3, Repro 3, Scope 2, Risk 2, Alignment 3. | `proceed` after confirming current status/process; add a short comment only if project norms require it, then reproduce in a branch. |
| B: 2021 feature request asking for a new high-level API, no maintainer activity, PR template says feature work is focused elsewhere. | Historical feature idea; no current direction. | Clarity 2, Repro n/a, Scope 1, Risk 2, Alignment 1. | `defer`; do not open a PR. If still valuable, `ask first` with a discussion question referencing current scope. |
| C: Open issue with a `good first issue` label but three linked PRs and a maintainer comment saying a design decision is pending. | Already discussed/attempted; design unresolved. | Clarity 2, Repro 2, Scope 1, Risk 1, Alignment 1. | `defer` or wait; do not duplicate work. Ask a focused question only if you can add useful evidence. |
| D: Documentation page contradicts observed behaviour of a mock-transport example on current commit. | Verifiable doc gap; process requires checking whether docs fixes should be a discussion or issue first. | Clarity 3, Repro 3, Scope 3, Risk 1, Alignment 2. | `ask first` if policy requires; otherwise follow documented contribution path. Smallest next step: capture line/path and proposed correction. |

Use your actual candidate evidence in the memo. The scenarios train judgement; they are not substitutes for current repository checks.

## 5. Write an issue decision memo

A strong memo fits on one page and links evidence to each judgement:

```markdown
# Issue decision memo
- Repository / snapshot commit / date:
- Issue or discussion URL:
- Title / status / labels / assignee:
- Last relevant activity (date and what happened):

## Problem and expected behaviour
...

## Evidence checked
- Original report and comments:
- Duplicate/related issue/PR/discussion search:
- Current source/tests/docs:
- Reproduction attempt:

## Triage
- Clarity (1-3) / evidence:
- Reproducibility (1-3) / evidence:
- Scope (1-3) / evidence:
- Risk (1-3) / evidence:
- Maintainer alignment (1-3) / evidence:

## Decision
`proceed` / `ask first` / `defer`

Reason, remaining unknowns, and smallest safe next step:
```

A strong memo states what would change the decision. For example: “If maintainers confirm the issue is still wanted and no one is working on it, proceed with reproduction; otherwise defer.”

## 6. Common mistakes and debugging

- **Claiming an issue because it is open.** Open does not mean available, in scope or welcome. Check assignments, comments, linked PRs and policy.
- **Ignoring discussion-first policy.** Submitting an unrequested PR can waste maintainer time and violate project instructions.
- **Searching only open issues.** Closed issues and merged PRs reveal prior decisions and duplicates.
- **Treating labels as authoritative.** `good first issue` may be stale; labels are hints.
- **Selecting only tiny or only large tasks.** Fit depends on clarity, reproducibility, scope and support, not line count.
- **Asking unfocused questions.** “Can I work on this?” without evidence is weaker than a concise summary of what you reproduced and one specific question.
- **Inventing certainty.** If you could not reproduce on current commit, say so and list attempted conditions.

**Debugging challenge:** find an old issue or PR that looks relevant at first glance. Compare its reproduction or claimed behaviour against current source and tests. Write a short note explaining whether it remains actionable, what changed, and which evidence supports your conclusion. Do not comment publicly unless you have decided the inquiry is appropriate.

**Checkpoint:** what would make you stop work on an issue even after spending several hours investigating it? List at least three evidence-based stop conditions.

## 7. Practical task: triage five candidates and decide

Work in `contribution/` in your workspace. Use real HTTPX issues/discussions for inspection unless unavailable, and clearly label any controlled scenario you use.

### Step 1 — Re-read current policy

Open `docs/contributing.md`, `.github/PULL_REQUEST_TEMPLATE.md`, issue templates if present and recent maintainer comments. Record the current contribution process in your memo header. Do not rely solely on the curriculum snapshot.

### Step 2 — Inspect at least five candidates

Browse HTTPX issues/discussions and inspect at least five candidates, including at least one closed/older item and at least one discussion or documentation-adjacent item if available. Record URL, title, status, date/last activity, labels, linked items and the key evidence you checked.

### Step 3 — Test the best candidate against current code

Choose the most promising candidate and attempt to verify the reported behaviour on your current checkout using a minimal script or test. If it cannot be verified, record exactly why. Do not edit production code yet.

### Step 4 — Write the memo

Fill `contribution/issue-assessment.md` using the template and memo structure above. Include all five inspected candidates in a short screening table, then a full memo for the chosen candidate or for your explicit `defer`/`ask first` decision. State missing information, a confidence level and the smallest next step.

### Step 5 — Sanity-check public communication

If your decision is `ask first`, draft a concise, respectful inquiry (not sent automatically) containing context, evidence, one focused question and no demands. If `proceed`, state which process step comes next. If `defer`, explain why walking away is the responsible choice.

## Acceptance criteria

- [ ] Current contribution policy and scope signals are cited from primary sources and summarized accurately.
- [ ] At least five candidates were screened with URLs/status/evidence checked; at least one closed/older item was included.
- [ ] The chosen candidate or rejection decision is based on the five triage dimensions with evidence.
- [ ] The decision is explicitly `proceed`, `ask first` or `defer`, with missing information and a safe next step.
- [ ] Any candidate verified against current source/tests has actual reproduction evidence; limitations are stated honestly.
- [ ] No maintainer approval, assignment or issue availability is claimed without evidence.
- [ ] No public comment/issue/PR is posted as part of this exercise.

## Deliverables

- `contribution/issue-assessment.md` — five-candidate screening table plus detailed decision memo.
- Optional draft inquiry text saved locally (clearly marked as `DRAFT — NOT POSTED`).
- Short verification script/notes under `contribution/evidence/` if you tested a candidate.
- A written checkpoint answer with at least three stop conditions.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — current discussion-first and bug-report guidance.
- [HTTPX pull-request template](https://github.com/encode/httpx/blob/master/.github/PULL_REQUEST_TEMPLATE.md) — current scope and checklist signals.
- [HTTPX issues](https://github.com/encode/httpx/issues) — candidate issues and labels.
- [HTTPX discussions](https://github.com/encode/httpx/discussions) — potential issue/idea conversations.
- [HTTPX pull requests](https://github.com/encode/httpx/pulls) — linked and prior work.
- [HTTPX documentation](https://www.python-httpx.org/) — evidence for expected behaviour.
- [GitHub: About issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues) — issue mechanics and triage concepts.
- [GitHub: Searching on GitHub](https://docs.github.com/en/search-github/searching-on-github) — search qualifiers and filters.
- [GitHub: Issue and PR templates](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests) — how templates shape reports.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — contribution etiquette and communication.
- [How to create a pull request in 4 min](https://www.youtube.com/watch?v=nCKdihvneS0) — optional video refresher on PR mechanics.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- `contribution/issue-assessment.md`.
- Candidate screening notes/log with URLs and inspection date.
- Optional reproduction script/notes and draft inquiry.
- Checkpoint answer.

## Reflection

1. Which triage dimension eliminated a candidate that first looked easy?
2. What evidence changed your confidence most?
3. If you chose `defer`, what condition would make you revisit the task later?
