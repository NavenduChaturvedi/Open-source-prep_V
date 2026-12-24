# Week 5 — Practical Python Engineering

## The mission

Week 4 gave TaskForge working features. This week makes it dependable. A program that works once on its author's laptop is a prototype; a program another developer can install, understand, debug and test is an engineered project.

## Learning outcomes

By the end of this week, you can:

1. Create and use an isolated Python virtual environment on Windows.
2. Install and record development dependencies reproducibly.
3. Explain the roles of project metadata, source layout and a README.
4. Debug a failure systematically using tracebacks, breakpoints and small experiments.
5. Use Python's logging module instead of scattering diagnostic `print()` calls.
6. Write useful pytest tests with fixtures, parametrisation and temporary files.
7. Test normal behaviour, boundaries, invalid input and persistence failures.
8. Refactor TaskForge so its domain logic can be tested without driving the entire CLI.
9. Produce a clear hand-off README and a small evidence-based quality report.

## TaskForge v2 acceptance criteria

- Existing Week 4 commands still work.
- The project runs with its documented interpreter and dependencies.
- `.venv/` is not committed.
- Dependency instructions are explicit and repeatable.
- Core task operations can be tested without invoking the terminal interface.
- Tests use temporary directories/files and do not alter a real task data file.
- Tests cover duplicate/invalid IDs, empty titles, invalid priorities, missing files and malformed stored JSON.
- Logs are useful, level-appropriate and do not expose unnecessary user data.
- `pytest` passes from the project root.
- README explains setup, commands, tests, data location and known limitations.

## Suggested structure

Adapt this to the existing Week 4 code; do not blindly rename everything.

```text
taskforge/
  taskforge/
    __init__.py
    __main__.py
    cli.py
    models.py
    service.py
    storage.py
  tests/
    conftest.py
    test_service.py
    test_storage.py
    test_cli.py
  data/                 # runtime data; normally git-ignored
  .venv/                # local environment; git-ignored
  .gitignore
  requirements.txt
  README.md
```

The names are suggestions. Preserve a working structure if it already separates these responsibilities cleanly.

## Definition of done

A fresh checkout can follow the README, create an environment, install dependencies, run TaskForge and run the test suite without relying on your machine-specific paths or existing data.
