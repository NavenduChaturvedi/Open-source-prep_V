# Week 9, Day 2 — Reproduce the issue and define acceptance criteria

**Global day:** 58  
**Session target:** 90 minutes  
**Goal:** Turn a selected issue into a reliable minimal reproduction and a testable definition of done.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Reproduction before implementation

A fix without a reliable reproduction is guesswork. Before editing production code, prove that the current version exhibits the reported behaviour. If you cannot reproduce it, document the gap and ask a focused question. Do not quietly reinterpret the issue until it matches something you can fix.

Create a dedicated branch only after you have confirmed the contribution process and selected a task. Record the base commit SHA. Run the smallest relevant test or script against the unmodified code. Save terminal output, environment details and a minimal example. Keep unrelated local changes out of the branch.

## 2. Define expected behaviour

Translate the issue into acceptance criteria. Each criterion should be observable. “Make redirects better” is not testable. “When configuration X is set and response Y is returned, the client exposes result Z and preserves documented header behaviour” is closer, provided the expected result is supported by the project's contract.

Use a behaviour table:

| Given | When | Then | Evidence |
|---|---|---|---|
| starting state | operation | observable result | docs, issue or maintainer note |

Include normal, boundary and failure cases only where relevant. Do not invent requirements. If the expected behaviour is ambiguous, ask before coding.

## 3. Reduce the reproduction

Remove unrelated application layers, database state, credentials and external dependencies. For HTTPX, prefer a mock transport or local test server if it can reproduce the issue. If a real network interaction is essential, document why and protect secrets. A reproduction should be small enough that a maintainer can understand it quickly.

Record versions, operating system, Python version, exact command, expected output and actual output. For nondeterministic issues, repeat the test and note frequency. If the problem occurs only with a particular async backend or protocol mode, isolate that variable.

## 4. Identify the first divergence

Trace from the public API toward the affected behaviour. Find the earliest point where actual state differs from expected state. That is often more useful than the final exception location. Record the function, input and observed state. Do not edit the code yet; the next lesson will turn this evidence into a regression test.

## Practical reproduction lab

Produce a reproduction bundle containing the issue URL, base SHA, environment, minimal script or test, command, expected/actual output, acceptance criteria and a source trace. If the issue cannot be reproduced, produce a diagnostic memo with the exact attempts and a maintainer question.

**Acceptance criteria:** another contributor can reproduce the issue or understand precisely why reproduction remains blocked. Acceptance criteria are observable and supported by project evidence.

**Debugging challenge:** alter one variable in the reproduction and show that the result changes. Explain why that variable is causally relevant rather than merely correlated.

**Checkpoint:** what should you do when an issue's expected behaviour conflicts with current documentation?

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
