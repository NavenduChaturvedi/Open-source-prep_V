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
