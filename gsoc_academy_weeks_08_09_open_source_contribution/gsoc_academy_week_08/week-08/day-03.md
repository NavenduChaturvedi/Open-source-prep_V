# Week 8, Day 3 — Execution tracing: follow a behaviour across files

**Global day:** 52  
**Session target:** 90 minutes  
**Goal:** Trace a real feature through unfamiliar code using call sites, tests, breakpoints and controlled observations.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Read code as a sequence of decisions

A function rarely tells the whole story. A user-visible behaviour may cross public methods, helper functions, model objects, transport interfaces and exception handlers. Reading only the function with the most familiar name leads to false confidence.

Execution tracing reconstructs the path taken for a specific input. It is different from architecture mapping: architecture is a relatively stable structural model; an execution trace is one concrete route through that structure under particular conditions.

Choose one small, deterministic HTTPX behaviour. Prefer a test that uses a mock or in-process transport so the trace does not depend on network access, credentials or remote server availability. Find the test first, then follow the production symbols it exercises.

## 2. A trace table

Record each step in order:

| Step | File and symbol | Input/state | Action | Output/next call |
|---|---|---|---|---|
| 1 | public API | caller arguments | validates/normalizes | internal method |
| 2 | request builder | normalized values | constructs request | transport boundary |
| 3 | transport | request object | performs or simulates I/O | response object |
| 4 | response path | raw response | applies policy/decoding | caller-visible result |

Replace these generic descriptions with actual HTTPX symbols. Include branches only when they matter to the chosen test. A trace should be reproducible: record the test name, command, Python version and repository SHA.

## 3. Use tools deliberately

Start with static navigation: “Find references”, “Go to definition”, `rg`, and reading callers. Then run the narrowest relevant test. If the test is too broad, inspect its fixtures and reduce the question. Use a debugger when static reading cannot reveal runtime values or branch selection.

A practical debugger workflow:

1. Identify the test and the production function.
2. Set a breakpoint at the boundary where the behaviour becomes unclear.
3. Run only that test.
4. Inspect arguments, local variables and relevant object attributes.
5. Step into one collaborator at a time.
6. Record the observed path, then remove the breakpoint.

Do not step through every line just because the debugger allows it. Ask a question before each pause: “Which value determines this branch?” or “What object crosses this interface?”

For a quick temporary trace, structured logging or a local print can help, but do not commit diagnostic noise. Prefer the debugger or an existing logging mechanism. Avoid logging secrets, authorization headers, cookies or full sensitive payloads.

## 4. Tests as executable narratives

Tests often show how maintainers expect a feature to behave. Read setup, action and assertion separately. Fixtures may hide important setup; follow them when necessary. A test named `test_client_...` may cover a public contract even if it calls internal helpers.

Do not assume a test proves more than it asserts. If a test only checks status code, it does not necessarily prove response headers, body shape, cleanup or retry behaviour. Write down the exact assertion and the scope it covers.

## 5. Practical execution trace

Select one HTTPX test that exercises a client request through a mock transport. Trace from test invocation to the caller-visible result. Your report must include the exact test node ID, command, commit SHA, at least five meaningful steps, two inspected runtime values, and links to the production code and assertions.

**Acceptance criteria:** a reviewer can rerun the exact test and follow your trace. Every claimed function call is supported by source or runtime evidence. Distinguish observed behaviour from inferred behaviour.

**Debugging challenge:** add a temporary breakpoint or diagnostic statement at a suspected boundary. Demonstrate that your chosen test reaches it, then remove the diagnostic change and confirm `git status` is clean.

**Checkpoint:** explain why a stack trace shows one failure path but does not automatically explain the root cause.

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
