# Day 5 — pytest fundamentals and fixtures

## Today’s target
Build a test suite that is repeatable, isolated and easy to extend.

## Lecture (45 min)

### 1. Tests are executable claims
A test should make one behaviour clear:
- arrange the initial state;
- act on the system;
- assert the observable result.

```python
def test_new_task_is_incomplete():
    task = create_task("Read docs", priority="high")
    assert task.title == "Read docs"
    assert task.completed is False
```

Test behaviour rather than private implementation details. If a harmless refactor breaks dozens of tests, the tests may be coupled too tightly to internals.

### 2. Test discovery and commands
pytest discovers files such as `test_*.py` and functions named `test_*`.

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest tests\test_storage.py -v
.\.venv\Scripts\python.exe -m pytest -k "invalid"
```

Run tests from the repository root.

### 3. Fixtures
A fixture prepares reusable test data or resources:

```python
import pytest

@pytest.fixture
def sample_task():
    return {"id": 1, "title": "Read docs", "priority": "high"}
```

A fixture is requested by naming it as a test function parameter. Use fixtures when setup is genuinely shared or when resource cleanup matters. Avoid creating a giant fixture that hides what a test depends on.

### 4. Temporary files
Never let tests modify your real TaskForge data. pytest's `tmp_path` fixture gives each test a temporary directory:

```python
def test_save_and_load(tmp_path):
    path = tmp_path / "tasks.json"
    save_tasks(path, [{"id": 1, "title": "Read docs"}])
    assert load_tasks(path) == [{"id": 1, "title": "Read docs"}]
```

The temporary directory is managed by pytest.

### 5. Parametrisation
When the same rule should be checked against several inputs:

```python
@pytest.mark.parametrize(
    "title",
    ["", "   ", "\t"],
)
def test_rejects_blank_title(title):
    with pytest.raises(ValueError):
        create_task(title)
```

This gives each input its own reported test case. Do not parametrise unrelated scenarios just to reduce line count.

### 6. Test errors deliberately
Use `pytest.raises` to assert a specific exception. A test that merely asserts “something failed” can accidentally pass for the wrong reason.

## Guided practice (20 min)

Write tests for:
1. creating a valid task;
2. rejecting a blank title;
3. rejecting an invalid priority;
4. saving and loading with `tmp_path`;
5. reporting a clear error for malformed JSON;
6. emitting an expected log record with `caplog`.

## Independent exercise (15 min)

Add parametrised tests for title and priority validation. Include at least one boundary case that you initially forgot.

## Review / evidence (10 min)

Run the full suite and record:
- test count;
- passing/failing count;
- one test that uses `tmp_path`;
- one parametrised test.

## Exit check
Why should a storage test use `tmp_path` instead of the real `data/tasks.json`?

## Expanded teaching module — pytest fundamentals and fixtures

A test is an executable claim about observable behaviour. Arrange the starting state, act, then assert the result. Test public behaviour rather than private implementation details; otherwise harmless refactoring can break a brittle suite.

pytest discovers files such as `test_*.py` and functions named `test_*`. Run it from the repository root with the intended interpreter: `python -m pytest -q`; target a file with `python -m pytest tests/test_storage.py -v`; filter with `-k invalid`.

Fixtures provide reusable setup. pytest injects a fixture when a test function requests its name. `tmp_path` gives each test an isolated temporary directory, ideal for persistence tests that must never touch real user data. Parametrize related inputs such as empty string, spaces and tabs for blank-title validation. Use `pytest.raises(ValueError)` to assert the specific expected exception; broad “some exception” assertions can pass for the wrong reason. Exercise: test valid creation, invalid title, invalid priority, missing ID, persistence round-trip and malformed JSON. Run twice and verify tests do not depend on order.

## Deep dive — A good test protects behaviour, not today's implementation

A test is a small experiment with a clear claim. It sets up a known state, performs one action and checks an observable result. If the claim is vague, the test will be vague too. If the test reaches deep into private implementation details, it may fail after a harmless refactor even though users see no change.

### Arrange, act, assert

```python
def test_filter_returns_only_incomplete_high_priority_tasks():
    tasks = [
        {"id": 1, "title": "Read docs", "priority": "high", "done": False},
        {"id": 2, "title": "Run tests", "priority": "high", "done": True},
        {"id": 3, "title": "Update README", "priority": "normal", "done": False},
    ]

    result = filter_tasks(tasks, done=False, priority="high")

    assert [task["id"] for task in result] == [1]
    assert len(tasks) == 3  # the input list was not structurally changed
```

The test name describes the behaviour. The assertion checks the result and an important side-effect contract. Avoid one giant test that checks creation, persistence, filtering and CLI output at once; when it fails, the cause is harder to isolate.

### Fixtures are named setup dependencies

A fixture is useful when setup is shared, expensive, or requires cleanup. pytest injects a fixture by matching its name to a test parameter. A fixture should make dependencies visible, not hide them. If a fixture creates a complex app with ten implicit settings, a reader may struggle to understand what the test is actually exercising.

### Isolate filesystem tests

```python
def test_save_load_round_trip(tmp_path):
    path = tmp_path / "tasks.json"
    save_tasks(path, [{"id": 1, "title": "Read docs", "done": False}])
    assert load_tasks(path) == [{"id": 1, "title": "Read docs", "done": False}]
```

`tmp_path` is unique to the test invocation. The test cannot accidentally overwrite a real TaskForge file. It also makes the test repeatable and independent of the developer's home directory.

### Parametrize a family of related cases

```python
import pytest

@pytest.mark.parametrize("title", ["", "   ", "\t"])
def test_rejects_blank_title(title):
    with pytest.raises(ValueError, match="title"):
        create_task(title)
```

Each value becomes a separately reported case. Parametrize when the same rule is being checked against related inputs. Do not combine unrelated scenarios into one table just to reduce code.

### Test the exact failure

`pytest.raises(ValueError)` checks the exception type. Adding `match="title"` can also check that the message is relevant. Avoid `pytest.raises(Exception)`: a `TypeError` caused by a bug could satisfy it even though the application should have raised `ValueError`.

### A practical test matrix

For task creation, include a valid title, empty title, whitespace-only title, valid priorities, invalid priority and default priority. For storage, include round-trip, missing file, malformed JSON, wrong top-level JSON type and an unwritable path where practical. For filtering, include empty input, no matches, multiple filters and proof that input ordering is preserved.

**Common mistake:** treating coverage percentage as proof of quality. A test suite can execute every line while checking almost nothing meaningful. Prefer tests that protect important user-visible behaviour and edge cases.

## Assigned lecture and learning resources

- **Primary video:** [freeCodeCamp — Pytest Tutorial: How to Test Python Code](https://www.youtube.com/watch?v=cHYq1MRoyI0). Key chapters: **00:06:06** first tests; **00:29:49** fixtures; **00:41:10** marks and parametrization; **00:55:24** mocking.
- **Supplementary video:** [Corey Schafer — Unit Testing with `unittest`](https://www.youtube.com/watch?v=6tNS--WetLI). This teaches general unit-testing principles using the standard-library framework; TaskForge's exercises use pytest, so do not confuse the two APIs.
- **Corey Schafer playlist:** [Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) — the playlist also includes a `unittest` lesson; use it only for general testing concepts, not as a substitute for the pytest-specific course.
- **Reference:** [pytest getting started](https://docs.pytest.org/en/stable/getting-started.html), [fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html), [parametrization](https://docs.pytest.org/en/stable/how-to/parametrize.html).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
