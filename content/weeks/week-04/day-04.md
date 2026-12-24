# Day 4 — Modules, project structure and command-line arguments

## Learning targets
Split a program into modules, understand imports and the module entry point, and parse command-line arguments with `argparse`.

## Lecture (25 min)

### 1. Why modules?
A module is a Python file that can define functions, classes, and variables. Splitting code by responsibility makes it easier to understand and test.

A simple structure:
```text
taskforge/
    __init__.py
    __main__.py
    cli.py
    operations.py
    storage.py
```
- `operations.py`: task business rules.
- `storage.py`: load/save JSON.
- `cli.py`: parse commands and call operations.
- `__main__.py`: enables `python -m taskforge`.

### 2. Imports
Prefer clear imports:
```python
from taskforge.operations import add_task
```
Avoid wildcard imports (`from module import *`) because they hide where names come from and can cause collisions.

Python searches for modules using `sys.path`. The current working directory and environment affect imports, so run the app from the project root using `py -m taskforge`.

### 3. Entry point
```python
def main():
    ...

if __name__ == "__main__":
    main()
```
This runs `main()` when the file is executed as a script, but not when imported as a module.

### 4. `argparse`
`argparse` is part of the standard library. It handles parsing, help text, type conversion, and invalid arguments.

A tiny example:
```python
import argparse

parser = argparse.ArgumentParser(description="TaskForge task tracker")
parser.add_argument("title", help="Task title")
parser.add_argument("--priority", choices=["low", "normal", "high"], default="normal")
args = parser.parse_args()
print(args.title, args.priority)
```
For multiple commands (`add`, `list`, `done`, `export`), use subparsers. Let `argparse` handle command-line syntax; keep task rules in separate functions.

## Demonstration (15 min)
Create the package directory and empty module files. Run:
```powershell
py -m taskforge --help
```
Build the top-level parser and an `add` subcommand. Then add `list`, `done`, and `export` subparsers with their arguments.

## Guided practice (20 min)
Implement parser construction in `taskforge/cli.py`. It should parse:
```powershell
py -m taskforge add "Read docs" --priority high
py -m taskforge list --status open
py -m taskforge done 3
py -m taskforge export tasks.csv
```
At this stage, commands may print parsed arguments. Connect real operations later.

## Independent challenge (15 min)
Add `--version` and a helpful description. Run `--help` at the top level and for each subcommand. Confirm invalid priority is rejected by `argparse` before application logic runs.

## Exit check (10 min)
1. Why split CLI parsing from business logic?
2. What does `if __name__ == "__main__":` protect?
3. Why is `argparse` preferable to manually splitting `sys.argv` for a multi-command CLI?

## Evidence (5 min)
Save the project tree and output of top-level and subcommand help.

## Further reading
- Python Tutorial — Modules: https://docs.python.org/3/tutorial/modules.html
- `argparse` tutorial: https://docs.python.org/3/howto/argparse.html
- `argparse` reference: https://docs.python.org/3/library/argparse.html
