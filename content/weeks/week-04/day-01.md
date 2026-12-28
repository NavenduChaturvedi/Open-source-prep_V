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

## Expanded teaching module — Collections are choices about operations

A collection should be selected from the operations the program needs, not because one type sounds advanced. TaskForge needs ordered display, lookup by ID, duplicate prevention and counting. A list preserves order and is easy to append to, but finding an ID requires scanning. A dictionary maps IDs to tasks and provides average-case constant-time lookup. A set answers membership questions and removes duplicates, but should not be used when display order is part of the contract. A tuple represents a fixed group of values.

Python names refer to objects. `b = a` does not copy a list; both names refer to the same object. A shallow copy creates a new outer list but nested dictionaries remain shared. Example: `a=[{"tags": ["docs"]}]`; `b=a.copy()`; `b[0]["tags"].append("bug")` also changes what is visible through `a`. Use deliberate copying only when independent ownership is required.

Worked example: build `{task["id"]: task for task in tasks}` for fast lookup, but validate IDs first: duplicate keys silently replace earlier entries. Exercise: implement `build_task_index(tasks)` that rejects missing or duplicate IDs. Test empty input, valid input, duplicate IDs and missing IDs. Explain whether returned task dictionaries are copies or shared references.

## Deep dive — Choose data structures by the questions you ask

The most useful way to compare collections is to ask what operations the application performs most often. Imagine TaskForge stores 5,000 tasks. The UI needs to preserve the order in which tasks were created, find one task by ID, prevent duplicate IDs, and show all distinct priorities. No single collection is ideal for every one of those jobs.

### A concrete model

```python
tasks = [
    {"id": 101, "title": "Read the contribution guide", "priority": "high", "done": False},
    {"id": 102, "title": "Run the test suite", "priority": "normal", "done": True},
    {"id": 103, "title": "Read the contribution guide", "priority": "low", "done": False},
]

# Preserve display order.
open_tasks = [task for task in tasks if not task["done"]]

# Answer a membership question.
priorities = {task["priority"] for task in tasks}

# Build an index for repeated lookup by ID.
by_id = {task["id"]: task for task in tasks}
print(by_id[102]["title"])
```

The list is a good source of truth when ordering matters. The set is useful when asking whether a priority exists or when producing unique values. The dictionary index is useful when many lookups by ID happen. Building the index costs a pass over the tasks; after that, lookup is average-case O(1). If you only perform one lookup, building an index may be unnecessary work.

### The aliasing trap, step by step

```python
original = [{"title": "Read docs", "tags": ["python"]}]
shallow = original.copy()
shallow[0]["tags"].append("beginner")

print(original[0]["tags"])  # ['python', 'beginner']
```

`copy()` made a new outer list, but it did not recursively copy the dictionary and nested tag list. Both outer lists still point to the same inner dictionary. This is not a Python bug; it is what a shallow copy promises. If TaskForge passes task dictionaries to a function, decide whether that function is allowed to mutate them. Make ownership and mutation rules explicit rather than copying everything automatically.

### Duplicate IDs are a data-integrity problem

A dictionary comprehension silently keeps the last value for a repeated key. That can hide corrupt input. Validate before indexing:

```python
def index_tasks(tasks):
    index = {}
    for task in tasks:
        task_id = task.get("id")
        if task_id is None:
            raise ValueError("Every task needs an id")
        if task_id in index:
            raise ValueError(f"Duplicate task id: {task_id}")
        index[task_id] = task
    return index
```

Notice that the function raises a clear error instead of quietly choosing which task wins. It also returns references to the original dictionaries. If callers mutate a dictionary obtained from the index, the corresponding item in the original list changes too.

### Think like an engineer

- If display order matters, what collection should own that order?
- If lookup by ID dominates, when is a dictionary index worth maintaining?
- If data is nested, what exactly does a shallow copy isolate?
- If two tasks have the same ID, should the program overwrite, reject, or merge them? For TaskForge, reject them: IDs identify records and must be unique.

### Practice with observable behaviour

Write tests for `index_tasks` with an empty list, two unique IDs, a duplicate ID, and a missing ID. Add one test proving whether the returned values are shared references or independent copies. Do not just test that the function returns a dictionary; test the contract that makes the dictionary safe to use.

**Common mistake:** using a set to store tasks because sets are fast. A set does not provide the list's positional ordering contract, and dictionaries inside tasks are unhashable. Use a set for hashable identity values such as IDs, not as a universal container.

## Assigned lecture and learning resources

- **Primary video:** [Corey Schafer — Lists, Tuples, and Sets](https://www.youtube.com/watch?v=W8KRzm-HUcc) (direct video; covers sequence/set behaviour and trade-offs).
- **Supplementary video:** [Corey Schafer — Dictionaries: Working with Key-Value Pairs](https://www.youtube.com/watch?v=daefaLgNkw0) (direct video). The full [Corey Schafer — Python Tutorials playlist](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) remains available for additional review; this is not an instruction to watch every video.
- **Reference:** [Python data structures](https://docs.python.org/3/tutorial/datastructures.html).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
