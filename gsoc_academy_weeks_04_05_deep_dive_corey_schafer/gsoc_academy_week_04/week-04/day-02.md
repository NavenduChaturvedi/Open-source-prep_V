# Day 2 — Functions, scope and Pythonic iteration

## Learning targets
Design small functions, understand local/global scope and return values, and use comprehensions, unpacking, `enumerate`, `zip`, and sorting.

## Lecture (25 min)

### 1. Functions are interfaces
A good function has a clear responsibility, explicit inputs, and a useful return value. Avoid functions that both perform unrelated work and print as a side effect.

```python
def is_overdue(days_remaining: int) -> bool:
    return days_remaining < 0
```
Type hints communicate intent; Python does not enforce them automatically at runtime.

### 2. Parameters
Know the difference:
- positional arguments;
- keyword arguments;
- default parameters;
- `*args` for extra positional arguments;
- `**kwargs` for extra keyword arguments.

Avoid mutable defaults:
```python
# Wrong: the same list is reused across calls
def add_item(item, items=[]):
    items.append(item)
    return items

# Better
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
```

### 3. Scope and return
A name assigned inside a function is local unless declared otherwise. Prefer passing dependencies as arguments and returning results instead of changing globals. A function without an explicit return returns `None`.

### 4. Comprehensions
```python
high_priority = [task for task in tasks if task["priority"] == "high"]
titles = {task["id"]: task["title"] for task in tasks}
priorities = {task["priority"] for task in tasks}
```
Use comprehensions for straightforward transformations. If a comprehension becomes difficult to read, use a normal loop.

### 5. Useful iteration tools
```python
for index, task in enumerate(tasks, start=1):
    print(index, task["title"])

for task_id, title in zip(ids, titles):
    print(task_id, title)

ordered = sorted(tasks, key=lambda task: task["title"].casefold())
```
`sorted()` returns a new list; `.sort()` mutates the list in place.

## Demonstration (15 min)
Refactor Day 1 code:
- remove repeated filtering logic;
- add a `count_by_priority` function;
- use `sorted(..., key=...)` for title ordering;
- use `enumerate` when displaying numbered tasks;
- avoid global task lists.

## Guided practice (20 min)
Implement:
```python
def count_by_priority(tasks) -> dict:
    ...

def get_open_titles(tasks) -> list[str]:
    ...

def sort_tasks(tasks, field="id") -> list[dict]:
    ...
```
Validate allowed sort fields. Do not let arbitrary user-provided keys cause an unexplained `KeyError`.

## Independent challenge (15 min)
Given a list of dictionaries representing tasks:
- generate a dictionary of task counts by status;
- create a list of display strings such as `"[high] Read docs"`;
- use `zip` to pair IDs with titles;
- explain why `zip` stops at the shortest iterable.

## Exit check (10 min)
1. What does a function return if it has no `return` statement?
2. Why are mutable default arguments dangerous?
3. What is the difference between `sorted(items)` and `items.sort()`?

## Evidence (5 min)
Save a short before/after refactor note and commit the functions.

## Further reading
- Python Tutorial — Defining Functions: https://docs.python.org/3/tutorial/controlflow.html#defining-functions
- Python Tutorial — Data Structures: https://docs.python.org/3/tutorial/datastructures.html
- Python Built-in Functions (`enumerate`, `zip`, `sorted`): https://docs.python.org/3/library/functions.html

## Expanded teaching module — Functions are contracts

A function is an interface: callers need to know its inputs, output, side effects and failure conditions. Prefer core functions that return data over functions that print, because returned values can be used by a CLI, web app, test or another function. For example, `count_open_tasks(tasks)` should return an integer; the CLI decides how to display it.

Python evaluates default parameter expressions once when a function is defined. Therefore `def add_tag(tag, tags=[]):` reuses the same list across calls. Use `tags=None`, then create a new list inside. `*args` gathers extra positional arguments into a tuple; `**kwargs` gathers keyword arguments into a dictionary. Use these when flexibility is genuinely part of the interface, not to avoid designing one.

Local variables belong to a function call. Avoid hidden global dependencies; pass data explicitly. `enumerate(items, start=1)` pairs items with indices, `zip(a,b)` pairs values until the shortest iterable ends, and `sorted(items, key=...)` returns a new list while `.sort()` mutates the original. Exercise: implement `get_open_titles`, `count_by_priority` and `sort_tasks`; state whether each mutates its input and what happens when a required key is absent.

## Deep dive — A function is a boundary with a contract

A function is more than a way to avoid repeating code. It gives a caller a promise: which inputs are accepted, what result is returned, what state may change, and what happens when an input is invalid. Good function design makes these promises small and testable.

### Trace the data flow

```python
def filter_tasks(tasks, *, done=None, priority=None):
    """Return matching tasks without changing the input list."""
    matches = []
    for task in tasks:
        if done is not None and task["done"] != done:
            continue
        if priority is not None and task["priority"] != priority:
            continue
        matches.append(task)
    return matches
```

The `*` makes `done` and `priority` keyword-only. That makes calls self-documenting: `filter_tasks(tasks, done=False)` is clearer than `filter_tasks(tasks, False)`. The result is a new list, but its task dictionaries are shared references. The function promises not to change the list structure; it does not promise deep copies of every task. State that distinction in documentation and tests.

### Default arguments are evaluated once

This is a classic bug:

```python
def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags
```

The same list object is reused across calls. The safe pattern is:

```python
def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
```

`None` acts as a signal to create a fresh list. This pattern is not a style preference; it prevents state leaking between independent calls.

### Scope and return values

A local variable belongs to the function call that created it. A returned value is how a function communicates a result to its caller. Avoid changing module-level variables from deep inside helper functions: hidden state makes tests order-dependent and makes it harder to understand why a value changed.

```python
def count_open(tasks):
    count = 0
    for task in tasks:
        if not task["done"]:
            count += 1
    return count

open_count = count_open(tasks)
```

The caller owns `open_count`; the helper owns the temporary `count`. This separation makes the function easy to test with different inputs.

### Comprehensions are transformations, not magic

```python
high_priority_titles = [
    task["title"]
    for task in tasks
    if task["priority"] == "high" and not task["done"]
]
```

Read it as: for each task, keep it when both conditions hold, then emit its title. If the comprehension becomes difficult to explain aloud, use a normal loop. Clarity beats compression. A dictionary comprehension can build an index; a set comprehension can collect unique values. Generator expressions produce values lazily and are useful when the consumer can process one item at a time.

### A small debugging exercise

Suppose `filter_tasks` returns the correct tasks, but changing a returned task's title also changes the original input. Is that a bug? It depends on the contract. If the contract says “new list” only, this is expected. If it says “independent result,” the implementation must copy each task. Write down the contract first, then choose the implementation and tests.

**Common mistakes:** using mutable defaults; forgetting `return`; returning a value on only some branches; changing caller-owned data unexpectedly; and writing a one-line comprehension that hides several nested conditions.

## Assigned lecture and learning resources

- **Primary video:** [Corey Schafer — Functions](https://www.youtube.com/watch?v=9Os0o3wzS_I) (direct video). For scope, watch [Corey Schafer — Variable Scope / LEGB](https://www.youtube.com/watch?v=QVdf0LgmICw). The full [Corey Schafer — Python Tutorials playlist](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) is available for further review.
- **Supplementary:** [Python functional programming HOWTO](https://docs.python.org/3/howto/functional.html) for iterator-oriented thinking.
- **Reference:** [Defining functions](https://docs.python.org/3/tutorial/controlflow.html#defining-functions).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
