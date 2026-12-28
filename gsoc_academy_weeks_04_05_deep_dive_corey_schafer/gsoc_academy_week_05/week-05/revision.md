# Week 5 Revision — Practical Python Engineering

## Virtual environments
- Create: `py -m venv .venv`
- Windows interpreter: `.\.venv\Scripts\python.exe`
- Install: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`
- Inspect interpreter: `python -c "import sys; print(sys.executable)"`
- Activation is optional; direct interpreter invocation is reliable.
- Ignore `.venv/`, caches and local runtime data.

## Dependencies and project setup
- Runtime dependencies are needed to run the application.
- Development dependencies support testing and development.
- `requirements.txt` records install requirements; it is not automatically a fully locked environment.
- `python -m package_name` executes `package_name/__main__.py`.
- `pyproject.toml` is the standard Python project configuration/metadata file, but do not add a build backend without a reason.

## Debugging
- Reproduce → minimise → inspect → hypothesise → change one thing → rerun → regression test.
- Read the exception at the bottom of a traceback first.
- `breakpoint()` enters the debugger.
- `p expression`, `n`, `s`, `c`, `l`, `q` are useful pdb commands.
- Never leave accidental breakpoints in committed code.

## Logging
- DEBUG: diagnostic detail.
- INFO: normal significant event.
- WARNING: unexpected but recoverable situation.
- ERROR: operation failed.
- CRITICAL: severe failure.
- Use `logging.getLogger(__name__)`.
- Use parameterised messages: `logger.info("Loaded %d tasks", count)`.
- `logger.exception(...)` includes traceback inside an exception handler.
- Do not log secrets or full user data by default.

## pytest
- Test names: `test_*.py`, `test_*`.
- Run: `python -m pytest -q`
- Select: `python -m pytest tests/test_storage.py -v`
- Filter: `python -m pytest -k "invalid"`
- Fixture: reusable setup/resource.
- `tmp_path`: isolated temporary directory.
- `monkeypatch`: temporarily change environment/attributes.
- `capsys`: capture stdout/stderr.
- `caplog`: inspect log records.
- `pytest.raises`: assert a specific exception.
- `pytest.mark.parametrize`: run one rule against multiple cases.

## Test quality
- Arrange, act, assert.
- Test observable behaviour, not incidental implementation.
- Include normal, boundary and failure cases.
- Avoid shared mutable state and test-order dependencies.
- Coverage measures execution, not correctness.
- A regression test protects a previously broken behaviour.

## TaskForge design
- CLI parses and displays.
- Service/domain layer enforces task rules.
- Storage layer reads and writes JSON.
- Pass file paths explicitly so tests can use `tmp_path`.
- Never silently overwrite malformed user data.

## Glossary
- **Virtual environment:** isolated package installation for a project.
- **Dependency:** external package the project relies on.
- **Reproducibility:** ability to recreate a working setup from documented instructions.
- **Traceback:** call stack and exception details for a failure.
- **Breakpoint:** intentional pause for interactive inspection.
- **Logging:** recording diagnostic events with severity and context.
- **Fixture:** reusable test setup or resource.
- **Parametrisation:** running the same test logic against multiple inputs.
- **Regression test:** test that prevents a fixed bug from returning.
- **Test isolation:** each test controls its own state and does not contaminate others.
- **Refactoring:** changing internal structure without changing externally observable behaviour.
