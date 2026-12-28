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

## Expanded teaching module — Files, paths and JSON persistence

A relative path is interpreted from the process working directory, not automatically from the source file. Use `pathlib.Path` to compose paths and make the data location predictable. `with path.open(..., encoding="utf-8")` closes the file even when parsing fails. JSON maps dictionaries to objects and lists to arrays, but it cannot directly represent arbitrary Python objects such as sets or Path instances.

Treat missing and malformed files differently. A missing file can be the normal first-run case; malformed JSON may contain recoverable user data and must not be silently replaced with an empty list. Validate the loaded top-level shape too:

```python
try:
    data = json.loads(path.read_text(encoding="utf-8"))
except FileNotFoundError:
    data = []
except json.JSONDecodeError as exc:
    raise ValueError("Task data is corrupted") from exc
if not isinstance(data, list):
    raise ValueError("Expected a JSON array")
```

Direct writes can leave partial files if interrupted. A safer later pattern writes a temporary file in the same directory and replaces the original. Exercise: test missing file, valid round-trip, malformed JSON and wrong top-level type; prove corrupted input is preserved.

## Deep dive — Persistence is a contract, not just writing bytes

When TaskForge saves tasks, it is making a promise: a later run should be able to reconstruct the same meaningful data. That promise raises practical questions. What happens if the file is missing? What if it contains malformed JSON? What if the program stops halfway through writing? What encoding is used? What happens when the path is a directory?

### Paths are objects, not strings to concatenate

```python
from pathlib import Path

data_dir = Path.home() / ".taskforge"
data_file = data_dir / "tasks.json"
data_dir.mkdir(parents=True, exist_ok=True)
```

`Path` joins path components using the platform's path rules. Avoid `"folder/" + filename`: separators differ between operating systems, and string concatenation does not understand path semantics. A path can be absolute or relative. A relative path is interpreted from the process's current working directory, which may differ depending on how the app is launched. For user data, choose a stable documented location rather than accidentally writing into whichever folder happens to be current.

### JSON represents data, not arbitrary Python objects

JSON supports objects, arrays, strings, numbers, booleans and null. It does not directly preserve Python classes, sets, tuples or `Path` objects. Convert your application model into JSON-compatible values deliberately.

```python
import json

tasks = [{"id": 7, "title": "Read docs", "done": False}]
text = json.dumps(tasks, indent=2, ensure_ascii=False)
restored = json.loads(text)
assert restored == tasks
```

A round-trip test checks that serialization and deserialization preserve the data your app cares about. It does not prove that invalid or old files are handled correctly; those need separate tests.

### Why use a context manager?

```python
with data_file.open("w", encoding="utf-8") as file:
    json.dump(tasks, file, indent=2, ensure_ascii=False)
```

The `with` statement ensures the file is closed when the block exits, including when an exception occurs. Explicit UTF-8 avoids platform-dependent default encodings. Use `"r"` to read, `"w"` to replace, and `"a"` to append text. Be careful: opening with `"w"` truncates the existing file immediately.

### Safer replacement with a temporary file

For a small local app, a simple write may be acceptable. If you want to reduce the chance of leaving a partially written JSON file, write the new content to a temporary sibling file, flush/close it, then replace the original:

```python
import json
from pathlib import Path

def save_tasks(path, tasks):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=2, ensure_ascii=False)
        file.write("\n")
    temporary.replace(path)
```

This is an atomic-replacement pattern on common local filesystems, but do not overclaim it as a universal durability guarantee. Production-grade durability may require flushing data to disk and considering filesystem behaviour. The important idea is that the old file remains untouched until the new representation is ready to replace it.

### Failure cases to test

- File does not exist: is this a first-run empty state or an error?
- JSON is truncated: show a useful error; do not silently overwrite it with an empty list.
- JSON parses but contains the wrong shape: validate that the top-level value is a list and each record has required fields.
- Parent directory is missing: create it if that is part of the storage contract.
- Path is a directory or read-only: report an `OSError` with the path context.

**Common mistake:** treating every load failure as “no tasks.” That can turn corrupted user data into an apparently empty account. Missing and corrupted files are different states and should be handled differently.

## Assigned lecture and learning resources

- **Primary video:** [Corey Schafer — File Objects: Reading and Writing to Files](https://www.youtube.com/watch?v=Uh2ebFW8OYM) (direct video; focus on modes, context managers and safe file handling).
- **Supplementary playlist:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) — select **“CSV Module - How to Read, Parse, and Write CSV Files”** for the next day's format concepts.
- **Reference:** [Reading and writing files](https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files), [pathlib](https://docs.python.org/3/library/pathlib.html), [json](https://docs.python.org/3/library/json.html).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
