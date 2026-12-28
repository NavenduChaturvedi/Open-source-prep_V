# Week 8 Revision — Understanding an Unfamiliar Codebase

## Reconnaissance and project health

- Start with primary sources: README, licence, contribution guide, PR template, changelog/releases, `pyproject.toml`, tests, CI and recent commits/issues/PRs.
- Record repository URL, default branch, commit SHA, inspection date and supported Python/runtime versions.
- Stars and popularity are attention signals, not proof of maintenance or responsiveness.
- HTTPX snapshot checked during curriculum preparation (2026-12-28): commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20`, `docs/contributing.md` contribution guide, Python `>=3.10`, BSD-3-Clause. Re-verify in your checkout.
- Contribution policy can change: HTTPX's guide asks contributors to start many proposals as discussions, and the PR template states low-level maintenance scope.

## Architecture mapping

- Find entry points: public package API (`httpx/__init__.py`), client classes (`_client.py`), top-level helpers (`_api.py`), models (`_models.py`), transports (`_transports/`).
- Separate curated public exports from underscore-prefixed internal modules; internal modules can still contain core behaviour.
- Follow imports/call sites rather than guessing from filenames. Record a responsibility, source path/symbol, collaborator, test evidence and confidence for each component.
- Key seam: clients delegate transport work through a transport interface, so `MockTransport`, ASGI/WSGI transports and real network transports can be substituted.
- Map data flow and error boundaries, not every file. Label verified facts versus inferred relationships.

## Execution tracing

- Choose one narrow user-visible behaviour (for example `test_redirect_301` in `tests/client/test_redirects.py`).
- Trace from exact test node ID and command: `Client.get`/`request` → `build_request` → `send` → `_send_handling_auth` → `_send_handling_redirects` → `_send_single_request` → `transport.handle_request` → response/redirect policy.
- Record file/symbol, input/state, action, output/next call and evidence for every step. Observe runtime values via logs, handler invocation counts or a debugger; label anything unobserved as inferred.
- A fresh client and top-level helpers default to `follow_redirects=False`; enabling it changes redirect behaviour.

## Environment and dependencies

- Read `docs/contributing.md`, `pyproject.toml`, `requirements.txt` and `scripts/install`, `scripts/test`, `scripts/check`, `scripts/lint`.
- Use an isolated virtual environment with a supported Python interpreter; do not weaken machine security policy to activate it.
- Classify dependencies: runtime (`certifi`, `httpcore==1.*`, `anyio`, `idna`), build backend, optional extras (`brotli`, `cli`, `http2`, `socks`, `zstd`) and development tools.
- HTTPX's test suite starts local servers on ports 8000 and 8001; a bind failure is an environment/setup issue to investigate before blaming library code.
- Record exact commands, interpreter path/version, OS/shell, install inputs, smoke checks and deviations. Never record secret values.

## Test architecture

- Inspect pytest configuration in `pyproject.toml`: `filterwarnings = ["error", ...]`, markers such as `network`, and test layout under `tests/`.
- Read `tests/conftest.py`: autouse `clean_environ` fixture clears proxy/SSL environment variables; an ASGI test app and session-scoped `server` fixture start a local uvicorn server.
- Distinguish deterministic `MockTransport` tests from local-server integration tests and network-marked tests.
- Explain fixture scope/cleanup and one order-dependence risk. A passing test proves only its assertions and exercised path; coverage is not correctness.

## Debugging and reproduction

- State a falsifiable problem: input/environment, operation, actual result, expected result and source of expectation.
- Build the smallest deterministic reproduction (prefer `MockTransport` or a local server); record versions, commit, exact command and repeatability.
- Change one variable at a time; locate the earliest divergence using source reading plus runtime observation.
- Distinguish expectation mismatch (e.g., default `follow_redirects=False`), controlled local defect (e.g., wrapper drops the flag) and environment failure (closed port, missing dependency).
- Use logging/breakpoints deliberately, redact secrets, remove diagnostics and inspect `git diff` before finishing.

## Investigation dossier

- `report.md` integrates snapshot/project profile, health/policy, environment, architecture, execution trace, test map, debugging investigation and contribution shortlist.
- Every major claim cites a path, symbol, test, command output or official doc; snapshot SHA/date is visible.
- Candidate opportunities are evidence-backed hypotheses with scores, uncertainties, policy constraints, a defer reason and a smallest safe next step — never claimed as approved work.
- Perform a handoff test: another learner should reproduce setup and a focused check from the dossier alone.

## Glossary

- **Entry point:** location where execution begins for a given interface.
- **Transport boundary:** interface through which clients send prepared requests and receive responses.
- **Fixture:** reusable test setup/cleanup; scope controls lifetime.
- **Test double:** substitute boundary such as `MockTransport`.
- **Call path:** sequence of calls for a behaviour.
- **Minimal reproduction:** smallest deterministic program demonstrating a behaviour.
- **Earliest divergence:** first observed point where actual state differs from expected.
- **Quality gate:** automated checks such as tests, lint, typing, coverage or docs build.
