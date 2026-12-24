# Day 5 — Files, pathlib and JSON persistence

## Learning targets
Read and write files with context managers, construct paths with `pathlib`, and persist TaskForge data as JSON.

## Lecture (25 min)

### 1. Context managers
Use `with` so files are closed even when an error occurs:
```python
with open("notes.txt", "r", encoding="utf-8") as file:
    text = file.read()
```
Specify UTF-8 for predictable text handling.

### 2. `pathlib`
```python
from pathlib import Path

data_dir = Path.home() / ".taskforge"
data_dir.mkdir(parents=True, exist_ok=True)
data_file = data_dir / "tasks.json"
```
A `Path` object represents a filesystem path. Use `/` to join path components; it handles platform-specific separators.

Do not assume the current working directory is the project directory. Store user data in a predictable location or make the path configurable.

### 3. JSON
JSON represents common data structures such as objects, arrays, strings, numbers, booleans, and null. Python's `json` module converts between JSON text and Python values:
```python
import json

with data_file.open("w", encoding="utf-8") as file:
    json.dump(tasks, file, indent=2)

with data_file.open("r", encoding="utf-8") as file:
    tasks = json.load(file)
```
Python dictionaries map to JSON objects; lists map to JSON arrays.

### 4. Missing and malformed files
A first run may have no data file. Handle `FileNotFoundError` as the normal empty-database case. Malformed JSON raises `json.JSONDecodeError`; do not silently overwrite corrupted user data. Report the problem and preserve the original file.

### 5. Atomicity (concept)
Writing directly to a file can leave partial content if the process stops mid-write. A stronger pattern is to write to a temporary file and then replace the original. Week 5 can improve persistence reliability; for now, understand the risk.

## Demonstration (15 min)
Implement `load_tasks(path)` and `save_tasks(path, tasks)` in `taskforge/storage.py`. Test:
- missing file returns an empty list;
- saved data can be loaded back;
- invalid JSON produces a clear error and is not silently erased.

## Guided practice (20 min)
Connect `add` and `list` commands:
1. Load existing tasks.
2. Add a task with a new ID.
3. Save tasks.
4. On `list`, load and display tasks.
5. Run the CLI in separate PowerShell commands to confirm persistence across processes.

## Independent challenge (15 min)
Make the storage path configurable with a `--data-file` global CLI option or a documented environment variable. Ensure the parent directory is created before writing. Avoid hard-coding a path tied to one computer.

## Exit check (10 min)
1. Why use `with` for file handling?
2. What is the difference between `json.load` and `json.loads`?
3. Why should malformed JSON not be treated as an empty task list and overwritten?

## Evidence (5 min)
Save a sample JSON data file (with fictional task data) and terminal output showing persistence across two runs.

## Further reading
- Python Tutorial — Reading and Writing Files: https://docs.python.org/3/tutorial/inputoutput.html
- `pathlib`: https://docs.python.org/3/library/pathlib.html
- `json`: https://docs.python.org/3/library/json.html
