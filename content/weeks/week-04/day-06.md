# Day 6 — CSV, iterators, generators and type hints

## Learning targets
Export tabular data to CSV, understand lazy iteration, write a generator, and use type hints to clarify interfaces.

## Lecture (25 min)

### 1. CSV is not “split on commas”
CSV has quoting and escaping rules. A title can contain commas or quotes, so use Python's `csv` module rather than `line.split(",")`.

```python
import csv

with open("tasks.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=["id", "title", "priority", "done"])
    writer.writeheader()
    writer.writerows(tasks)
```
`newline=""` is the recommended pattern for CSV files.

### 2. Iterable, iterator, generator
- **Iterable:** something you can loop over.
- **Iterator:** object that produces values one at a time with `next()`.
- **Generator:** a convenient way to create an iterator, commonly using `yield`.

A list stores all its elements in memory. A generator can produce values lazily, which is useful for large data or pipelines.

```python
def open_tasks(tasks):
    for task in tasks:
        if not task["done"]:
            yield task
```
You can loop over it or pass it to another function. Once exhausted, a generator is normally consumed.

### 3. Composable transformations
```python
open_high_priority = (
    task for task in tasks
    if not task["done"] and task["priority"] == "high"
)
```
Lazy pipelines can be efficient, but avoid making code cryptic. Use a named function when it improves clarity.

### 4. Type hints
```python
def find_task(tasks: list[dict], task_id: int) -> dict | None:
    ...
```
Hints help readers, editors, and static analysis tools. Python does not automatically enforce them at runtime. More precise types can be introduced later with `TypedDict`, dataclasses, or domain classes.

## Demonstration (15 min)
Implement `export_tasks_csv(tasks, output_path)` using `csv.DictWriter`. Export tasks containing commas and quotes in their titles, then open the CSV in a spreadsheet editor or inspect it with Python.

## Guided practice (20 min)
Implement:
```python
from collections.abc import Iterable, Iterator

def iter_open_tasks(tasks: Iterable[dict]) -> Iterator[dict]:
    ...

def export_tasks_csv(tasks: Iterable[dict], output_path: str) -> None:
    ...
```
Use `yield` for the iterator and `csv` for the export. Add return and parameter annotations.

## Independent challenge (15 min)
Write a generator that yields task titles in a chosen priority order without building an intermediate list. Compare it with a list-comprehension solution. Explain when the generator is useful and when the list is simpler.

## Exit check (10 min)
1. Why should CSV be handled with the `csv` module?
2. What does `yield` do?
3. Are type hints runtime validation?

## Evidence (5 min)
Save an exported CSV and a short note explaining the difference between a list and generator.

## Further reading
- Python Tutorial — Generators: https://docs.python.org/3/tutorial/classes.html#generators
- `csv` module: https://docs.python.org/3/library/csv.html
- `typing`: https://docs.python.org/3/library/typing.html
- `collections.abc`: https://docs.python.org/3/library/collections.abc.html
