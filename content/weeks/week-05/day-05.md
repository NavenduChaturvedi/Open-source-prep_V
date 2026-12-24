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
