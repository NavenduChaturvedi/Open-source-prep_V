# Week 9, Day 1 — Issue triage: choose a contribution that fits the project

**Global day:** 57  
**Session target:** 90 minutes  
**Goal:** Select a bounded, current contribution opportunity by reading project policy, issue history, scope and maintainer expectations.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. The best first issue is not necessarily the easiest-looking one

A `good first issue` label is an invitation to investigate, not a promise that the task is simple, available or appropriate for you. A one-line change can touch a subtle public contract. A documentation fix can require understanding complex behaviour. The real question is whether you can explain the problem, reproduce or verify it, estimate the scope and follow the project's contribution process.

Start with the HTTPX contribution guide. It asks contributors to begin with discussion for many potential bugs and feature requests, so do not assume that every issue should immediately become a pull request. Read issue templates, labels, linked discussions, related PRs and maintainer comments. Check whether the issue is open, current, assigned, duplicated or already addressed in a branch.

## 2. Triage dimensions

Assess an issue across five dimensions:

- **Clarity:** is expected behaviour stated and supported by docs or maintainer discussion?
- **Reproducibility:** can you demonstrate the behaviour locally?
- **Scope:** can you identify a bounded set of files and tests?
- **Risk:** could the change affect compatibility, security, protocols or many callers?
- **Alignment:** does the issue fit project direction and contribution policy?

A useful first contribution usually has a narrow behavioural change, a testable acceptance condition and a clear maintainer signal. Avoid choosing an issue solely because it has no comments; it may be stale or difficult.

## 3. Read the conversation, not just the title

Read the original report, reproduction details, maintainer questions, later comments and linked PRs. Search for the same symptom elsewhere. Look at current source and tests to see whether the reported behaviour still exists. If an issue is old, verify it against the current branch. A historical bug may already be fixed.

Before claiming work, follow the project's process. If the contribution guide asks for a discussion, open or join the appropriate discussion with a concise question and evidence. If the issue asks contributors to comment before starting, do so. Never imply that maintainers have assigned or approved the task unless they have.

## 4. Write an issue decision memo

Include issue/discussion URL, current status, last relevant activity, expected behaviour, evidence source, reproduction status, affected areas, likely tests, estimated scope, project policy and decision (`proceed`, `ask first`, `defer`). Explain what information is still missing.

## Practical triage lab

Inspect at least five candidate HTTPX issues or discussions. Do not assume all are suitable. Pick one candidate or explicitly decide that none is appropriate. For a documentation-only fallback, select a verifiable gap in official docs and confirm the contribution guide's process before editing.

**Acceptance criteria:** your chosen task has current evidence, bounded scope, a clear expected result and a project-aligned next step. If maintainer permission is needed, the deliverable is a well-written inquiry, not an unauthorized PR.

**Debugging challenge:** find an old issue that appears relevant. Compare its reproduction against current code and tests. Explain whether it remains actionable.

**Checkpoint:** what would make you stop work on an issue even after spending several hours investigating it?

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
