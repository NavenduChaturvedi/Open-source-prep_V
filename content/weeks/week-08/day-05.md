# Week 8, Day 5 — Test architecture: understand how maintainers prove behaviour

**Global day:** 54  
**Session target:** 90 minutes  
**Goal:** Navigate HTTPX's test discovery, fixtures, parametrization, test doubles and CI so you can identify the right test for a code path and explain what it does and does not prove.

## Learning objectives

By the end of this session, you can:

- Explain how tests encode supported behaviour, edge cases and architectural boundaries.
- Locate pytest configuration, shared fixtures and test helpers in a real repository.
- Distinguish unit, integration and end-to-end tests without relying only on labels.
- Explain fixture scope/cleanup and recognize order-dependence risks.
- Map three concrete behaviours (normal, error, edge/parametrized) to real tests and state the limits of their assertions.
- Identify the project's automated quality gates from CI and scripts.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study HTTPX's test layout, pytest configuration, fixtures and quality gates. |
| Exercise | 45 | Inspect tests for three behaviours and run focused tests with captured evidence. |
| Review | 15 | Complete the test map, checkpoint and acceptance checklist. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Test discovery:** the process by which the runner finds test files, classes/functions and parametrized cases according to configuration.
- **Fixture:** reusable setup/cleanup supplied to a test. Scope determines how long it lives (function, class, module, session).
- **Parametrization:** running the same test function over multiple named inputs.
- **Test double:** a substitute for a real collaborator; HTTPX uses `MockTransport` for deterministic responses.
- **Integration test:** verifies multiple real components collaborating, such as `Client` plus a local ASGI test server.
- **Regression test:** protects against a previously observed defect; it may be unit or integration level.
- **Coverage:** which lines/branches executed during tests. High coverage does not prove strong assertions.
- **Flaky test:** fails or passes nondeterministically due to order, timing, randomness or external state.
- **Quality gate:** an automated check required before a change is accepted, such as tests, lint, type checks or docs build.

## 1. Tests are part of the project's design

A mature suite is not a pile of assertions. It encodes supported behaviour, edge cases, compatibility expectations and architectural seams. Reading tests teaches you what maintainers promise users and how they isolate nondeterministic dependencies such as network, time, filesystem or concurrency.

At the curriculum snapshot on **2026-12-28** (commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20`), HTTPX's tests live under `tests/`, with areas such as `tests/client/`, `tests/models/`, `tests/test_api.py`, `tests/test_timeouts.py`, `tests/test_redirects.py` (under `tests/client/`) and shared support in `tests/conftest.py` and `tests/common.py`. Test names and layout mirror behaviours and package areas, making relevant tests discoverable by search.

Start with configuration. `pyproject.toml` at the checked snapshot includes:

```toml
[tool.pytest.ini_options]
addopts = "-rxXs"
filterwarnings = [
  "error",
  # project-specific ignores follow ...
]
markers = [
  "copied_from(source, changes=None): ...",
  "network: marks tests which require network connection. ...",
]
```

Two practical consequences: warnings are treated as errors unless specifically ignored, so a newly introduced warning can fail tests; and the `network` marker lets some environments exclude tests that need external connectivity. CI and contributor scripts define which environments run which markers.

## 2. Match a behaviour to its tests

Choose one public behaviour and search for tests mentioning its public API, related exception or output. Read setup, action and assertion separately. Follow helper fixtures only as far as necessary.

Useful test categories:

- **Unit-ish with a controlled transport:** `tests/client/test_redirects.py` uses `httpx.MockTransport(redirects)` to exercise redirect policy without sockets.
- **Integration with local test server:** `tests/client/test_client.py` and `tests/test_api.py` use the `server` fixture running a small ASGI app locally.
- **Parametrized error boundary:** `test_get_invalid_url` runs the same failure contract for three named malformed URLs.
- **Timeout behaviour:** `tests/test_timeouts.py` runs async tests with explicit `Timeout` settings and expects specific timeout exception classes. One connect-timeout test carries the `network` marker because it reaches an external address.

A test's value depends on what it proves, not on the folder name. An integration-style test using the local server can still exercise a very narrow contract.

## 3. Fixtures and parametrization

`tests/conftest.py` defines shared fixtures and helpers. At the checked snapshot it includes:

- an autouse function-scoped `clean_environ` fixture that copies the environment, removes proxy/SSL-related variables (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY`, `SSL_CERT_FILE`, `SSL_CERT_DIR`, `SSLKEYLOGFILE`), yields, then restores the original environment;
- an ASGI test application with routes for `/status/<code>`, `/echo_body`, `/echo_headers`, `/slow_response` and others;
- a session-scoped `server` fixture that starts a `uvicorn` server in a background thread with a small ASGI app and stops it after tests.

Fixtures centralize setup and cleanup, but hidden setup can obscure dependencies. Inspect definition and scope when a fixture is unfamiliar:

```python
# Illustrative shape of fixture-scope reasoning, not a file to add to upstream tests
def test_requests_are_isolated(client, tmp_path):
    # If a client fixture is function-scoped, each test gets fresh state.
    # If it is session-scoped and mutated, tests may influence one another.
    assert client.timeout is not None
```

Parametrization communicates cases explicitly. For example, the verified `test_get_invalid_url` uses `pytest.param(..., id=...)` to name cases such as `scheme-not-http(s)`, `no-scheme` and `no-host`. Parametrize when the contract is the same across meaningful inputs; do not cram unrelated scenarios into one test.

Mocking is useful at boundaries. `MockTransport` implements the transport interface and calls a handler, so client logic can be tested deterministically. Over-mocking internal helpers can make tests assert only that mocks called each other while real integration is broken.

## 4. CI and project quality gates

Inspect `.github/workflows` and `docs/contributing.md`. At the checked snapshot, the contributor guide states that `scripts/test` runs checks and tests locally, `scripts/test` spawns servers on ports 8000/8001, `scripts/check` runs formatting check, mypy and ruff, `scripts/lint` applies auto-format/lint changes, and CI enforces a 100% coverage threshold. The exact matrix and commands can change; read the current workflow YAML rather than relying on this summary.

A practical check sequence is:

```bash
# Focused test first
scripts/test tests/client/test_redirects.py::test_redirect_301

# Then a small test module
scripts/test tests/client/test_redirects.py

# Check formatting, typing and lint separately when diagnosing failures
scripts/check
```

On Windows without a POSIX shell, invoke the equivalent tools from your activated `venv` or Git Bash/WSL as documented in your environment record. If a tool is not installed or a server port is occupied, report the environment limitation rather than marking the check “passed”.

## 5. Common mistakes and debugging

- **Treating a green test as universal proof.** `test_redirect_301` checks final status, URL and history length; it does not prove every redirect case or header rule.
- **Ignoring fixture scope.** Session-scoped mutable objects can create order-dependent failures. Read `conftest.py` and test setup.
- **Misreading parametrization counts.** One test function with three `pytest.param` cases produces multiple node IDs; record the specific case you ran.
- **Running all tests before one narrow test.** Broader suites make failures harder to interpret and can hit ports or network markers.
- **Assuming coverage is correctness.** A line can execute without a meaningful assertion; the project's 100% threshold is a floor, not proof.
- **Calling every test “unit”.** Name what components are real and what is substituted.

**Debugging challenge:** inspect the autouse `clean_environ` fixture and the `server` fixture. Explain one failure each could prevent (for example leaked proxy variables altering a test, or repeated server startup cost) and one subtle risk each introduces (environment state hidden from a test author, or shared session resource if mutated). Do not modify upstream tests.

**Checkpoint:** why can a completely green suite still miss a bug? Give a concrete example based on an assertion gap you found in one of the tests you inspected.

## 6. Practical task: produce a test map

### Step 1 — Inspect configuration and helpers

Read `pyproject.toml`'s pytest/coverage sections, `tests/conftest.py`, `tests/common.py` if present, and one CI workflow under `.github/workflows`. Record framework, config path, markers, warning policy, coverage threshold, fixtures and test layout in `investigation/test-map.md`.

### Step 2 — Choose three behaviours

Select and inspect real tests for:

1. **A normal path:** for example `tests/client/test_redirects.py::test_redirect_301` or `tests/client/test_client.py::test_get`.
2. **An error path:** for example `tests/client/test_client.py::test_raise_for_status` or `tests/test_api.py::test_get_invalid_url`.
3. **An edge or parametrized case:** for example one `test_get_invalid_url` case in `tests/client/test_client.py` such as `scheme-not-http(s)`, or a timeout case in `tests/test_timeouts.py`.

Use source reads to identify the fixtures used, production symbols exercised, exact assertions and what is *not* proven. For each, note whether it uses a mock transport, local server or external `network` marker.

### Step 3 — Run focused tests

From your isolated contributor environment, run each chosen node ID individually and record the command, pass/fail/skip result and environment assumptions. If the test requires the `server` fixture, verify ports 8000/8001 are free. Capture a short output excerpt, not a giant log.

### Step 4 — Fill the map

Create `investigation/test-map.md` with a table containing:

| Behaviour | Node ID | Fixtures / doubles | Production path | Assertions | Not proven |
| --- | --- | --- | --- | --- | --- |

Add a short note on fixture scope and one order-dependence risk you identified.

### Step 5 — Check your evidence

Confirm every row cites real paths/names from your checkout and actual command output. Separate observed results from interpretation. Do not edit repository tests.

## Acceptance criteria

- [ ] The test map identifies pytest configuration, test layout and the project's automation/quality-gate files.
- [ ] At least three behaviours (normal, error, edge/parametrized) link to exact, real test node IDs.
- [ ] Each row states fixtures/test doubles, production symbols exercised, assertions and what the test does not prove.
- [ ] At least one fixture's scope/cleanup and one order-dependence risk are explained accurately.
- [ ] Mock-based tests are distinguished from local-server or network-marked tests.
- [ ] Exact focused commands and honest results are recorded.

## Deliverables

- `investigation/test-map.md` — configuration summary, three-behaviour test table, fixture/order-risk notes.
- Updated `investigation/commands-run.md` — focused test commands, results and relevant environment details.
- A written checkpoint answer citing a concrete assertion gap.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX tests tree](https://github.com/encode/httpx/tree/master/tests) — test layout and examples.
- [HTTPX test configuration and fixtures](https://github.com/encode/httpx/blob/master/tests/conftest.py) — shared environment cleanup, ASGI app and server fixture.
- [HTTPX redirect tests](https://github.com/encode/httpx/blob/master/tests/client/test_redirects.py) — mock-transport tests.
- [HTTPX client tests](https://github.com/encode/httpx/blob/master/tests/client/test_client.py) — client/server and parametrized error tests.
- [HTTPX timeout tests](https://github.com/encode/httpx/blob/master/tests/test_timeouts.py) — async timeout contracts and network marker.
- [HTTPX project metadata](https://github.com/encode/httpx/blob/master/pyproject.toml) — pytest options, markers, warnings and coverage settings.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — test/check/lint commands and coverage expectation.
- [pytest documentation](https://docs.pytest.org/en/stable/) — discovery, assertions and running focused tests.
- [pytest fixtures guide](https://docs.pytest.org/en/stable/how-to/fixtures.html) — fixture scope, autouse and cleanup.
- [pytest parametrization guide](https://docs.pytest.org/en/stable/how-to/parametrize.html) — named parameter cases.
- [Pytest tutorial for Python testing](https://www.youtube.com/watch?v=cHYq1MRoyI0) — optional video introduction to pytest.
- [GitHub Actions documentation](https://docs.github.com/en/actions) — understanding workflow runs and checks.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- `investigation/test-map.md`.
- Focused test commands and outputs in `investigation/commands-run.md`.
- Short checkpoint response with a concrete assertion gap example.

## Reflection

1. Which fixture hid the most important setup from first glance?
2. Which test gave you the clearest example of a narrow assertion versus a broad claim?
3. What additional test would you inspect or propose next, based only on evidence?
