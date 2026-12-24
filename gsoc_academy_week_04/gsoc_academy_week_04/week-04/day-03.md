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
