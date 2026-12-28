# Week 8, Day 6 — Debugging and issue reproduction: turn a symptom into evidence

**Global day:** 55  
**Session target:** 90 minutes  
**Goal:** Investigate a real or controlled failure using a minimal reproduction, environment record, expected/actual behaviour and source trace.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. A bug report is a technical experiment

“HTTPX is broken” is not a useful report. A good report lets another person reproduce the same behaviour under stated conditions. It separates what happened from what you think caused it. Your first task is to reduce uncertainty, not to propose a patch.

Write the problem as a falsifiable statement: “Given input X under environment Y, operation Z produces actual result A, while the documented or expected result is E.” Include a minimal script or test, exact command, versions and traceback. Remove unrelated application code until the smallest failing case remains.

## 2. Expected and actual behaviour

Expected behaviour must come from evidence: official docs, an established API contract, an existing test, a maintainer statement or a clearly described user requirement. Do not declare something a bug just because you expected a different result. Libraries often have intentional behaviour around timeouts, redirects, streaming, exceptions and async lifecycle.

For HTTPX, compare the behaviour across relevant dimensions only when they are relevant: sync versus async client, request method, transport, protocol version, redirect configuration, timeout settings or response streaming. Do not create a giant matrix without a hypothesis.

## 3. Reproduction protocol

1. Record repository SHA and local environment.
2. Write the shortest script or test that shows the behaviour.
3. State the expected result and cite the source of that expectation.
4. Run it more than once if nondeterminism is suspected.
5. Change one variable at a time.
6. Trace the relevant source path and identify the first point where observed state diverges from expectation.
7. Preserve logs while redacting secrets and personal data.

A useful issue report includes title, environment, reproduction steps, expected result, actual result, traceback/output, minimal example and any relevant workaround. Do not attach huge logs without explaining which section matters.

## 4. Distinguish defect from environment problem

A port conflict, missing optional dependency, unsupported Python version or proxy configuration can look like a library defect. Check the environment before blaming the code. Conversely, do not dismiss a reproducible failure as “user setup” without evidence. Compare against supported versions and the project's documented setup.

Do not test against production credentials or private services. Use mock transports or local test servers where possible. Never paste tokens, cookies, authorization headers or private URLs into a public issue.

## 5. Practical investigation

Investigate one candidate bug from an existing issue or create a controlled failure in a small local harness. If using an upstream issue, confirm it is still open and not already fixed. If no suitable issue exists, do not invent one or report a deliberate mistake as an upstream defect; label the exercise as a controlled debugging lab.

**Acceptance criteria:** provide a minimal reproduction, exact environment, expected/actual comparison, evidence source for expected behaviour, relevant source path and a clear statement of what is known versus uncertain.

**Debugging challenge:** make the reproduction fail for an environmental reason (for example, a deliberately invalid local port), then distinguish that from the target behaviour. Explain the evidence that separates the two.

**Checkpoint:** what evidence would make you confident enough to ask maintainers whether a behaviour is a bug?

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
