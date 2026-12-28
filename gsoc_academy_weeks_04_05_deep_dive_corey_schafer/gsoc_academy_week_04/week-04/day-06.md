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

## Expanded teaching module — CSV, iterators, generators and typing

CSV is not safely parsed with `line.split(",")`: fields may contain commas, quotes and newlines. Use `csv.DictWriter` and open output with `newline=""`, `encoding="utf-8"`. Test a task title containing a comma and a quote.

An iterable can produce an iterator; an iterator remembers its position; a generator function uses `yield` to produce values lazily. A list comprehension builds all results immediately. A generator expression computes values as they are requested. Lazy processing can reduce memory for large inputs, but generators are generally consumed once and may defer errors until iteration. For seven tasks, a list may be clearer.

Type hints document interfaces and help editors/static analysis, but Python does not enforce them at runtime. For example, `Iterable[Task]` says a function accepts something it can iterate over; `Iterator[Task]` says it yields tasks. Exercise: implement a generator yielding open tasks and export them to CSV. Explain why a generator may save memory and why sorting it may require materializing values.

## Deep dive — Streaming data and explicit data contracts

CSV, iterators, generators and type hints all help manage data flow. The common theme is making it clear what shape of data moves through a program and when that data is produced.

### CSV is a format with rules

This is unsafe:

```python
row = line.split(",")
```

A title such as `"Read docs, then review"` contains a comma that belongs inside one field. CSV also supports quoting, escaped quotes and newlines inside quoted fields. Use Python's `csv` module:

```python
import csv

with open("tasks.csv", newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    for row in reader:
        print(row["title"], row["priority"])
```

`newline=""` lets the CSV module handle newline conventions correctly. `DictReader` uses the header row as dictionary keys. Validate required headers before processing, because `row["priority"]` will fail if the file has no such column.

### Iterable, iterator and generator

An **iterable** is an object you can loop over. An **iterator** is an object that produces the next item when asked and remembers its current position. A **generator** is a convenient way to create an iterator, often using `yield`.

```python
def incomplete_tasks(tasks):
    for task in tasks:
        if not task["done"]:
            yield task

for task in incomplete_tasks(tasks):
    print(task["title"])
```

The generator does not build a second list containing every incomplete task. It produces one matching task at a time as the loop requests it. This is useful for large files, pipelines and data that may not fit comfortably in memory. A generator is usually consumed once; after it is exhausted, iterating it again produces no values. If you need to reuse results, materialize them with `list(...)` intentionally.

### Lazy pipeline versus eager list

```python
high_titles = (
    task["title"]
    for task in tasks
    if task["priority"] == "high" and not task["done"]
)

for title in high_titles:
    print(title)
```

The generator expression is lazy. A list comprehension would compute and store all matching titles immediately. Neither is always better: use a list when you need indexing, length or repeated traversal; use a generator when you want one-pass processing or want to avoid an intermediate collection.

### Type hints communicate intent

```python
from typing import Iterable

Task = dict[str, object]

def incomplete_tasks(tasks: Iterable[Task]) -> list[Task]:
    return [task for task in tasks if not task["done"]]
```

Type hints help readers, editors and static-analysis tools. Python does not automatically enforce them at runtime. If untrusted JSON comes in, validate it; a type annotation does not transform a string into an integer or guarantee a dictionary has a key.

For more precise models, `TypedDict` can describe expected dictionary keys, while dataclasses can represent structured records. Do not introduce either before the simpler list-of-dictionaries model becomes difficult to maintain.

### Practical import/export contract

Export a stable column order (`id,title,priority,done`). On import, validate headers, parse IDs into integers, normalize the completion field explicitly, and reject unknown priorities. Do not rely on Python's truthiness for strings: `bool("False")` is `True`. Convert accepted text values deliberately, for example only `"true"` and `"false"`.

**Exercise:** stream tasks from a CSV file, count incomplete tasks without building a second list, and report malformed rows with their line numbers. Compare memory and clarity with an eager implementation.

## Assigned lecture and learning resources

- **Primary videos:** [Corey Schafer — CSV Module](https://www.youtube.com/watch?v=q5uM4VKywbA) and [Corey Schafer — Generators](https://www.youtube.com/watch?v=bD05uGo_sVI). The full [Corey Schafer — Python Tutorials playlist](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) is available for further review.
- **Supplementary reference:** [Generators](https://docs.python.org/3/howto/functional.html#generators), [csv module](https://docs.python.org/3/library/csv.html), [typing](https://docs.python.org/3/library/typing.html).
- **Study note:** the playlist is a library, not a requirement to watch all 158 videos. Watch only the named topic(s).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
