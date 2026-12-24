# Day 1 — Python collections and the data model

## Learning targets
Choose suitable built-in data structures, understand mutability and references, and model TaskForge tasks as dictionaries inside a list.

## Lecture (25 min)

### 1. Python collections compared with C
- `list`: ordered, mutable sequence. Similar in use to a dynamic array, not a linked list.
- `tuple`: ordered, immutable sequence. Useful for fixed records or values that should not be reassigned.
- `set`: unordered collection of unique hashable values. Useful for membership and deduplication.
- `dict`: key-value mapping with insertion order preserved. Average-case lookup is typically efficient; use it when values are naturally accessed by key.

Do not choose a structure because it sounds sophisticated. Choose it because it matches the operations you need.

### 2. Mutability and aliasing
```python
first = ["python", "git"]
second = first
second.append("linux")
print(first)  # the same list object was modified
```
Assignment binds another name to the same object; it does not automatically copy a list or dictionary.

A shallow copy duplicates the outer container:
```python
copy = first.copy()
```
Nested mutable objects are still shared. Deep copying is a separate operation and should be used only when needed.

### 3. Hashability and sets/dictionary keys
Dictionary keys and set elements must be hashable. Strings, integers, and tuples of hashable values can be keys; lists and dictionaries cannot. This is why `{"a": 1}` is a valid mapping but `{["a"]: 1}` is not.

### 4. TaskForge task model
Start with a simple record:
```python
task = {
    "id": 1,
    "title": "Read Python docs",
    "priority": "high",
    "done": False,
}
tasks = [task]
```
For this project, a list of dictionaries is sufficient. A database or custom class would be unnecessary complexity at this stage.

## Demonstration (15 min)
Create `scratch.py` and experiment with:
- list append, remove, slicing;
- dictionary lookup with `[]` and `.get()`;
- set deduplication and membership;
- tuple unpacking;
- aliasing versus copying.

Predict each output before running it.

## Guided practice (20 min)
Implement these pure functions in `task_data.py`:
```python
def make_task(task_id, title, priority="normal"):
    ...

def find_task(tasks, task_id):
    ...

def filter_tasks(tasks, done=None, priority=None):
    ...
```
Requirements:
- `make_task` returns a dictionary with `id`, `title`, `priority`, and `done`.
- `find_task` returns the matching task or `None`.
- `filter_tasks` returns a new list and does not mutate the original list.
- `done=None` means no status filter.

## Independent challenge (15 min)
Given a list of task dictionaries:
1. Produce a set of all distinct priorities.
2. Produce a dictionary mapping each priority to the number of tasks.
3. Return the titles of incomplete tasks in alphabetical order.
4. Explain which operations are O(n) in the straightforward implementation and why.

## Exit check (10 min)
1. Why can a list not be used as a dictionary key?
2. What happens when two variables refer to the same list and one appends an item?
3. When would a set be more suitable than a list?

## Evidence (5 min)
Save `day01_notes.md` with the collection choice table and commit your working `task_data.py` to Git.

## Further reading
- Python Tutorial — Data Structures: https://docs.python.org/3/tutorial/datastructures.html
- Python Tutorial — More on Lists: https://docs.python.org/3/tutorial/datastructures.html#more-on-lists
- Python Tutorial — Dictionaries: https://docs.python.org/3/tutorial/datastructures.html#dictionaries
