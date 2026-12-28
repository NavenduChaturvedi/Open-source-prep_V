# Week 9, Day 3 — Regression tests: make the bug fail for the right reason

**Global day:** 59  
**Session target:** 90 minutes  
**Goal:** Write a focused regression test that demonstrates the defect before the fix and protects the intended contract afterward.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. A regression test captures a failure contract

A regression test should fail on the buggy implementation for the reason described in the issue, then pass after a correct fix. If it fails because of a syntax error, missing fixture or unrelated setup issue, it is not useful evidence. If it passes before the fix, it does not reproduce the regression.

Read the project's nearby tests before writing your own. Match its naming, fixture use, assertion style and parametrization conventions. In HTTPX, use the test infrastructure already provided where possible. Do not create a second test server or custom helper if a suitable fixture exists.

## 2. Arrange, act, assert

Structure the test so the reader can identify setup, operation and expected result. Keep the setup minimal. Use explicit assertions that describe the contract. Avoid asserting private implementation details unless the issue is specifically about an internal invariant. Public behaviour tests are usually more resilient than tests that require an exact sequence of private helper calls.

For an exception, assert the exception type and meaningful message or state only if the message is part of the intended contract. For response behaviour, assert the status, headers or body that matter. Do not assert every property just because it is available.

## 3. Prove the test is meaningful

Run the new test against the unmodified base implementation. It should fail in the expected way. Save the failure output. Then temporarily apply a minimal local change or use a known-good reference only if safe to demonstrate the test's expected pass; do not commit a speculative fix in this lesson. Restore the source exactly and confirm the test fails again.

A test that passes only because the mock is configured to return the expected answer may be testing the mock, not the production code. Ensure the real code path under test is invoked. Avoid over-mocking internal collaborators.

## 4. Edge cases and determinism

Add only edge cases that follow from the issue's contract. Consider empty input, missing optional values, invalid values, boundary sizes, cancellation, cleanup or repeated calls when relevant. Do not turn one regression test into an unbounded matrix. Tests should be deterministic and independent of remote services unless the project explicitly has a network-marked suite.

## Practical test lab

Write one focused regression test using project conventions. Capture the failing output on the base branch. Explain why it fails, which production path it exercises, and which acceptance criterion it protects. Ensure the test is isolated and repeatable.

**Acceptance criteria:** the test fails on the buggy baseline for the target behaviour, uses existing fixtures where appropriate, asserts observable contract and passes when the defect is correctly resolved.

**Debugging challenge:** deliberately weaken one assertion until the test passes for an incorrect result. Restore the assertion and explain the false positive.

**Checkpoint:** why is “the test is green” insufficient without knowing whether it failed before the fix?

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
