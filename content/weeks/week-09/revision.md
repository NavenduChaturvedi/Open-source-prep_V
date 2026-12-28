# Week 9 Revision — From Issue to Open-Source Contribution

## Issue triage

- Read current project policy: HTTPX's contribution guide, PR template, issue/discussion guidance and recent maintainer comments.
- Search open and closed issues, discussions and PRs for duplicates, earlier decisions and active work.
- Treat `good first issue` labels as discovery hints, not guarantees of availability, simplicity or approval.
- Triage across five evidence-backed dimensions: clarity, reproducibility, scope, risk and maintainer alignment.
- End with an explicit decision: `proceed`, `ask first` or `defer`, with remaining unknowns and the smallest safe next step.
- Avoid claiming an issue, approval or assignment without verification.

## Reproduction and acceptance criteria

- Record repository/helper version, commit SHA, date, OS, Python/HTTPX versions, exact command and environment.
- Write a minimal deterministic reproduction (prefer `httpx.MockTransport` or local server); remove unrelated layers while preserving the mismatch.
- State expected behaviour with its evidence source (docs, test, docstring/contract, maintainer statement) and record actual output.
- Translate the task into observable Given/When/Then acceptance criteria.
- If non-reproduction occurs, record attempts and ask a focused question instead of inventing certainty.
- Locate the earliest divergence, separating observed facts from hypotheses.

## Regression tests

- Match existing project/lab test layout, naming, fixtures and assertion style.
- Use arrange/act/assert and assert observable contracts (status, URL, history, body, exception type) rather than private implementation details.
- A meaningful regression test fails on the unmodified buggy baseline for the intended behavioural reason, then passes after the fix.
- Mock external boundaries such as the transport, not the production code under test.
- Keep tests deterministic, isolated and proportionate; avoid weakened assertions that create false positives.
- Controlled helper contract: `fetch(..., follow_redirects=True)` follows redirects, while `False` returns the initial redirect response.

## Root-cause fix

- Explain the causal chain from first divergence to symptom before editing.
- Make the smallest correct change that satisfies the contract, preserving opt-out and companion behaviour.
- Controlled lab root cause: `fetch()` dropped its `follow_redirects` argument before calling `client.get()`, so HTTPX used the client default `False`. Fix by forwarding `follow_redirects=follow_redirects` (or configuring the one-request client consistently).
- Follow local conventions: HTTPX requires Python `>=3.10`, strict mypy, Ruff formatting/linting and warning-as-error pytest configuration; check current scripts.
- Avoid scope creep: no unrelated refactors, renames, formatting churn or dependency upgrades.

## Validation and self-review

- Layer checks: new regression test → original reproduction → related tests → broader/static checks (scripts/test, check, lint or documented equivalents) → complete diff inspection.
- Record exact commands and honest outcomes: pass, fail, skipped or blocked. Never say “all tests pass” if only focused tests ran.
- Pre-existing failures need baseline evidence from the unmodified base commit.
- Inspect `git status`, `git diff --check`, `git diff --stat` and full diff for generated artifacts, secrets, debug leftovers, missing tests/docs and unintended API changes.
- Review correctness, tests, compatibility/risk, readability and scope like a maintainer. HTTPX test suite uses ports 8000/8001 and CI expects 100% coverage.

## Git workflow and pull-request communication

- Branch from the correct documented base, verify remotes before pushing and stage explicit paths after inspecting the staged diff.
- Write focused commits with clear behaviour-focused messages; follow project sign-off/commit conventions where required.
- Use the project's PR template. Explain problem, motivation, implementation, exact test/validation evidence, risks/limitations and verified related work.
- Use closing keywords such as `Closes #123` only when the PR fully resolves that verified issue and conventions support it.
- Label drafts/simulations clearly; do not publish local simulation content or claim unverified submission, approval or merge.

## Review and dossier

- Treat feedback as project information: classify correctness, missing tests, scope/design, style, documentation and vague concerns.
- Respond with an addressed change + evidence, an evidence-based alternative, or a focused clarifying question.
- Rerun affected checks after revisions and make each change traceable.
- Assemble an end-to-end dossier: triage memo, reproduction, regression test, fix, validation table, final diff, PR draft, review responses and retrospective.
- Possible PR outcomes include merged, revised, closed without merge, redirected to discussion or waiting; none alone defines your worth as a developer.
- Keep real activity, peer/simulated review and local-only work unambiguously labelled.

## Glossary

- **Triage:** assessing clarity, reproducibility, scope, risk and alignment before deciding what to do.
- **Minimal reproduction:** smallest deterministic setup showing the behaviour under stated conditions.
- **Acceptance criterion:** observable Given/When/Then condition that must hold when resolved.
- **Regression test:** test protecting a previously observed contract from returning.
- **False positive:** test passes even though behaviour is wrong because assertions are too weak or the code under test is bypassed.
- **Earliest divergence:** first point where observed state differs from expected.
- **Validation table:** structured record of check, exact command, result and evidence.
- **Residual risk:** remaining uncertainty not eliminated by tests or static checks.
