# Week 9, Day 5 — Validation and self-review: think like a maintainer

**Global day:** 61  
**Session target:** 90 minutes  
**Goal:** Validate the patch at multiple levels and review the complete diff for correctness, compatibility, security and unintended changes.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. A passing regression test is the beginning

A patch can pass its new test and still break a neighbour. Validation should be layered: regression test, affected test module, broader project test suite, lint/type/static checks and manual reproduction. Follow the repository's documented commands. For HTTPX, its contributor guide documents `scripts/test`, `scripts/lint` and `scripts/check`; inspect current instructions and environment requirements before running them.

The full suite may start local servers or require optional dependencies. Read the project guide and test markers. A failed environment setup is not automatically a product regression. Record which checks ran, which were skipped and why.

## 2. Review the diff as a separate task

First inspect the file list, then the diff. Ask:
- Does every changed line support the issue?
- Did generated files or local artifacts enter the patch?
- Are public interfaces or defaults changed?
- Are exceptions handled consistently?
- Are tests deterministic and meaningful?
- Are docs updated where users need them?
- Did the patch accidentally expose secrets or sensitive data?
- Is the change compatible with supported Python versions?

Read your code as if you did not write it. If a reviewer needs a long verbal explanation to understand a small patch, improve the code or PR description.

## 3. Quality checks and evidence

Use formatters and linters rather than manually guessing style. Do not auto-format the entire repository unless the project expects it. Type checks can reveal interface mismatches not covered by runtime tests. Coverage can show whether a new branch is exercised, but a coverage percentage is not proof of test quality.

Keep a validation table:

| Check | Command | Result | Evidence / note |
|---|---|---|---|
| Regression | exact node ID | pass/fail | output |
| Related tests | documented command | pass/fail | output |
| Lint | project script | pass/fail | output |
| Type/static checks | project script | pass/fail | output |
| Manual reproduction | minimal example | expected/unexpected | output |

Never report a check as passed if it was not run. A skipped check must be labelled skipped, not green.

## 4. Review risk and scope

Consider backwards compatibility, performance, error semantics, resource cleanup and async cancellation where relevant. A small patch in a core HTTP client can affect many users. Explain why the risk is bounded and what evidence supports that judgement. If you discover the fix needs a broader design change, stop and discuss scope with maintainers.

## Practical validation lab

Run all applicable project checks. Inspect the final diff and produce a maintainer-style review with: correctness, tests, compatibility, readability, scope and outstanding risks. Fix issues you identify, then rerun affected checks.

**Acceptance criteria:** every executed check is recorded accurately; the diff is focused; no secrets/generated artifacts are included; the original reproduction is fixed; unresolved risks are explicit.

**Debugging challenge:** introduce an unrelated whitespace or generated-file change, notice it during diff review and remove it. Explain why reviewing the entire diff matters even when tests pass.

**Checkpoint:** what is the difference between test evidence, static-analysis evidence and reviewer judgement?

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
