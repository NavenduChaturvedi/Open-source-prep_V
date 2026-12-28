# Week 8, Day 5 — Test architecture: understand how maintainers prove behaviour

**Global day:** 54  
**Session target:** 90 minutes  
**Goal:** Navigate test discovery, fixtures, parametrization, mocking and CI so you can identify the right test for a code path.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Tests are part of the project's design

A mature test suite is not just a pile of assertions. It encodes supported behaviour, edge cases, compatibility expectations and architectural boundaries. Reading tests helps you learn what the project promises to users. It also shows how maintainers isolate nondeterministic dependencies such as network access, time, filesystem state or concurrency.

Start with test configuration in `pyproject.toml`, `pytest.ini` or `tox.ini` if present. Look for default options, markers, warning policies, coverage configuration and test paths. Then inspect `conftest.py` files. Fixtures can create clients, transports, temporary directories or test servers. Understand fixture scope and cleanup before reusing one.

## 2. Match a behaviour to its tests

Choose one public behaviour and search for tests that mention its public API, related exception or expected output. Search by symbol and by behaviour words. Read the test's setup, action and assertion. Follow helper fixtures only as far as necessary.

Classify tests:
- **Unit:** isolates a small unit and replaces collaborators.
- **Integration:** verifies multiple components work together.
- **End-to-end:** exercises a broader user-visible workflow.
- **Regression:** protects against a previously observed defect. A regression test can also be a unit or integration test.

These categories overlap. A test's value depends on what it proves, not the label in its filename.

## 3. Fixtures and parametrization

Fixtures centralize setup and cleanup. They can make tests concise, but hidden setup can obscure what a test actually depends on. When a fixture is unfamiliar, inspect its definition and scope. Be cautious with session-scoped mutable state: one test can affect another if objects are shared and mutated.

Parametrization runs the same behavioural contract across several inputs. It is useful for status codes, URL forms, timeout values or error variants. It is not a reason to cram unrelated scenarios into one test. Each case should communicate why the input matters.

Mocking is useful at boundaries. For an HTTP client, a mock transport can return deterministic responses without network calls. Mock only what you need. Over-mocking internal functions can make tests pass while the real components are incompatible.

## 4. CI reveals the project's quality gates

Inspect `.github/workflows` and the contribution guide. Identify which Python versions and operating systems are tested, which checks run, and whether docs or type checks are separate. CI is a snapshot of automated expectations, not proof that every user environment is supported.

The HTTPX guide documents wrapper scripts for tests, linting and checks. Use those commands rather than guessing. Run a focused test first; then the project-level command if the environment supports it. Do not repeatedly run a network-dependent suite without reading its requirements.

## 5. Practical test map

Choose three behaviours: one normal path, one error path and one edge case. For each, record the test node ID, fixtures used, production symbols exercised, assertions, and what the test does not prove. Run each test independently and capture output.

**Acceptance criteria:** your test map links at least three behaviours to real tests, explains important fixtures and distinguishes mock-based from network/integration coverage.

**Debugging challenge:** identify a fixture that is broader than you expected. Explain its scope and one way shared state could cause order-dependent tests. Do not alter the upstream test suite.

**Checkpoint:** why can a green test suite still miss a bug? Give a specific example based on an assertion gap you found.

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
