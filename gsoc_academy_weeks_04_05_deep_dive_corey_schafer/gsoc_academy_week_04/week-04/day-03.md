# Day 3 — Exceptions, validation and defensive input handling

## Learning targets
Distinguish syntax errors from runtime exceptions, validate inputs, raise meaningful exceptions, and handle expected failures without hiding bugs.

## Lecture (25 min)

### 1. Error categories
- **Syntax error:** Python cannot parse the program.
- **Exception:** execution reaches an operation that cannot proceed, such as converting `"abc"` to an integer.
- **Logical bug:** program runs but produces the wrong result.

A traceback is useful evidence. Read the final exception line and then follow the traceback to the relevant code.

### 2. Catch specific exceptions
```python
try:
    task_id = int(raw_value)
except ValueError:
    print("Task ID must be an integer.")
```
Do not write `except:` or `except Exception:` as a reflex. Broad catches can hide programming errors and make debugging painful.

### 3. Validate at boundaries
Validate user input when it enters the application:
- title is not empty after trimming;
- priority belongs to an allowed set;
- ID has the expected type and exists;
- imported data has the required structure.

Keep validation close to the boundary, but do not duplicate the same rule in five unrelated places.

### 4. Raise exceptions deliberately
```python
VALID_PRIORITIES = {"low", "normal", "high"}

def validate_title(title: str) -> str:
    cleaned = title.strip()
    if not cleaned:
        raise ValueError("Task title cannot be empty.")
    return cleaned
```
Use `ValueError` for a value of the right general type but outside allowed values. Use `TypeError` when the type itself is inappropriate.

### 5. `else` and `finally`
- `else` runs when the `try` block completes without an exception.
- `finally` runs whether or not an exception occurred; useful for cleanup, though context managers are often better for files.

## Demonstration (15 min)
Test your task functions with:
- empty title;
- whitespace-only title;
- unknown priority;
- non-integer ID;
- missing task ID;
- empty task list.

Observe the traceback when a failure is not handled, then add a narrow and useful validation path.

## Guided practice (20 min)
Implement:
```python
def validate_title(title: str) -> str:
    ...

def validate_priority(priority: str) -> str:
    ...

def parse_task_id(raw_value: str) -> int:
    ...
```
Use clear error messages. Do not silently change invalid priority to `"normal"`; reject it and explain the allowed values.

## Independent challenge (15 min)
Add a `complete_task(tasks, task_id)` operation. Decide what it should do if:
- the ID is not an integer;
- the ID does not exist;
- the task is already complete.

Document the chosen behaviour. Avoid using exceptions for ordinary branching when a simple return value is clearer.

## Exit check (10 min)
1. Why is `except Exception` often a bad default?
2. When is `ValueError` appropriate?
3. What is the difference between a syntax error and a runtime exception?

## Evidence (5 min)
Save a table of invalid input, expected response, and actual response. Commit your validation changes.

## Further reading
- Python Tutorial — Errors and Exceptions: https://docs.python.org/3/tutorial/errors.html
- Built-in Exceptions: https://docs.python.org/3/library/exceptions.html

## Expanded teaching module — Exceptions are evidence

A syntax error prevents Python from parsing the program. An exception occurs during execution. A logical bug produces the wrong result without necessarily raising anything. Read a traceback from its final exception line upward: the last line identifies the exception; the frames show the call path. The root cause may be an invalid value created several calls earlier.

Validate untrusted input at the boundary. `ValueError` is appropriate when a value has the right general type but is outside the allowed domain; `TypeError` indicates an inappropriate type. Normalize once, then pass the normalized value inward:

```python
VALID = {"low", "normal", "high"}
def validate_priority(raw: str) -> str:
    value = raw.strip().lower()
    if value not in VALID:
        raise ValueError("priority must be low, normal or high")
    return value
```

Catch only failures you can handle. `except ValueError` around `int(raw_id)` is sensible; a bare `except:` can hide programming errors and even intercept shutdown signals. `else` runs when the try block succeeds; `finally` is for cleanup. Drill: trigger a ValueError, KeyError, blank-title validation failure and a logical counting bug. Classify each and identify the smallest responsible fix.

## Deep dive — Exceptions describe failure; validation protects boundaries

A command-line program receives values from people, files and external systems. Those values are not automatically trustworthy. A user may type an invalid task ID; a JSON file may be truncated; a path may point to a directory; a permission may be missing. The job of defensive programming is not to prevent every possible failure. It is to identify expected failure modes, report them clearly, and avoid hiding programming defects.

### Separate three kinds of problems

1. **Invalid user input:** the user supplied a priority outside `low`, `normal`, `high`. This is a validation failure and should produce a helpful message.
2. **Environmental failure:** the data file cannot be opened because it is missing or access is denied. The program may recover, ask the user to choose another path, or stop with context.
3. **Programming defect:** code assumes a dictionary has a key that the program itself forgot to create. Catching every exception and continuing can hide this defect.

### Catch the narrowest useful exception

```python
import json
from pathlib import Path


def load_tasks(path):
    path = Path(path)
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return []  # documented first-run behaviour
    except json.JSONDecodeError as exc:
        raise ValueError(f"Task file is not valid JSON: {path}") from exc
    except OSError as exc:
        raise RuntimeError(f"Could not read task file: {path}") from exc

    if not isinstance(data, list):
        raise ValueError("Task file must contain a JSON array")
    return data
```

The `except` blocks distinguish missing data from malformed data and operating-system errors. `raise ... from exc` preserves the original exception as the cause, which is invaluable when debugging. Returning an empty list for a missing file is a product decision: it is reasonable for a first-run app, but dangerous if the file disappearing could mean data loss. Choose deliberately.

### Validate at the boundary

```python
VALID_PRIORITIES = {"low", "normal", "high"}

def validate_task(title, priority):
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Task title must be a non-empty string")
    if priority not in VALID_PRIORITIES:
        allowed = ", ".join(sorted(VALID_PRIORITIES))
        raise ValueError(f"Priority must be one of: {allowed}")
```

Validate once when untrusted data enters the application. Internal functions can then rely on the invariant that a task has a non-empty title and valid priority. Re-validating the same object in every function adds noise; never validating it creates fragile assumptions.

### Understand `else` and `finally`

`else` runs only when the `try` block completed without an exception. `finally` runs whether the operation succeeded or failed, and is commonly used for cleanup. For files, prefer `with`: the context manager already guarantees that the file is closed. Do not add `finally: file.close()` around a `with` block.

### Debug the failure, don't silence it

Bad:

```python
try:
    save_tasks(tasks)
except Exception:
    pass
```

This tells the user that nothing happened and destroys the evidence needed to diagnose why. Better: catch the specific expected failure at the CLI boundary, display a useful message, and preserve the traceback in logs when appropriate.

**Practice:** deliberately test missing file, malformed JSON, valid JSON with the wrong top-level type, invalid priority, and a permission error where your operating system permits it. For each case, state whether the program should recover, show a user error, or let a programming defect surface.

## Assigned lecture and learning resources

- **Primary video:** [Corey Schafer — Using Try/Except Blocks for Error Handling](https://www.youtube.com/watch?v=NIWwJbo-9_8) (direct video; watch the full explanation of `try`, `except`, `else` and `finally`).
- **Supplementary playlist:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) — use the error-handling lesson as a second explanation if desired.
- **Reference:** [Python errors and exceptions](https://docs.python.org/3/tutorial/errors.html).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
