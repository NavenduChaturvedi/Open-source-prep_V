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

## Expanded teaching module — Modules and command-line interfaces

Modules group related responsibilities. For TaskForge, `cli.py` parses arguments and formats output; `operations.py` implements task rules; `storage.py` persists data; `__main__.py` makes `python -m taskforge` possible. The dependency direction should flow from CLI toward operations and storage, not from storage back into terminal presentation.

Python resolves imports using `sys.path`, which is influenced by the active interpreter, working directory and environment. If an import behaves differently depending on where you launch the program, inspect `sys.executable`, `sys.path` and the current working directory before changing imports randomly. Prefer explicit imports over `from module import *`.

`argparse` is part of the user-facing contract: help text, defaults, choices and exit behaviour matter. Example: define an `add` subcommand with a positional title and `--priority` constrained to `low`, `normal` or `high`. Run both `python -m taskforge --help` and `python -m taskforge add --help`. Exercise: add `--data-file PATH`, pass it explicitly through the CLI to the storage layer, and test both default and custom paths.

## Deep dive — Modules create boundaries; packages create an application shape

A module is one Python source file. A package is a directory that groups modules under one importable name. Splitting a program is not about creating the largest number of files; it is about giving each part one reason to change.

### Separate policy from presentation

For TaskForge, consider these responsibilities:

- `operations.py`: rules such as creating, completing and filtering tasks.
- `storage.py`: reading and writing persisted data.
- `cli.py`: parsing arguments and printing user-facing messages.
- `__main__.py`: application entry point for `python -m taskforge`.

A useful dependency direction is CLI → operations → storage. The storage module should not import the CLI just to print an error. If low-level storage code depends on terminal formatting, the layers have become tangled.

### What happens during an import?

When Python imports a module, it executes the module's top-level statements the first time that module is loaded in a process, then caches the module object in `sys.modules`. This is why top-level code should generally define functions, classes and constants rather than immediately run the whole application. Importing a module should not unexpectedly create files, prompt the user or launch a command.

### The entry-point guard

```python
# taskforge/cli.py

def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return run_command(args)


if __name__ == "__main__":
    raise SystemExit(main())
```

When the file is executed directly, `__name__` is `"__main__"`. When another module imports it, `__name__` is its module name and the guarded call does not run. Passing `argv` explicitly makes the parser easier to test: tests can supply a list of arguments without modifying the real process command line.

### Let argparse do the parsing

```python
import argparse

def build_parser():
    parser = argparse.ArgumentParser(prog="taskforge")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="Create a task")
    add.add_argument("title")
    add.add_argument("--priority", choices=["low", "normal", "high"], default="normal")

    done = commands.add_parser("done", help="Complete a task")
    done.add_argument("task_id", type=int)
    return parser
```

`argparse` handles help output, conversion and invalid choices before application logic runs. `type=int` converts the argument or reports an error. `choices` rejects unsupported priority values. This is preferable to manually splitting strings because shell quoting, optional flags and error messages are already handled.

### Test the interface without testing the whole application

Test `build_parser()` with argument lists such as `["add", "Read docs", "--priority", "high"]`. Assert the parsed namespace. Separately test `create_task()` and storage. This keeps parser tests fast and makes failures local: a parser failure is not confused with a JSON persistence failure.

**Common mistakes:** wildcard imports; circular imports; running application work at import time; using the current working directory as an implicit data location without documenting it; and mixing printed text with business rules. Run the app from the project root and inspect `sys.executable`, `sys.path` and `Path.cwd()` when imports behave unexpectedly.

## Assigned lecture and learning resources

- **Primary video library:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU). Select **“Import Modules and Exploring The Standard Library”**; focus on imports, module search and reusable code.
- **Reference:** [Python modules](https://docs.python.org/3/tutorial/modules.html) and [argparse tutorial](https://docs.python.org/3/howto/argparse.html).
- **Practice:** run `python -m taskforge --help` and inspect the generated usage text.

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
