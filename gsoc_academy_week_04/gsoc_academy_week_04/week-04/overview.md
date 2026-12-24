# Week 4 — Practical Python refresh

## Mission
Turn existing programming knowledge into confident, idiomatic Python for small developer tools. This is not a beginner programming course: it assumes the learner understands variables, loops, functions, arrays/lists, basic algorithms, and has written some Python before.

The week's running project is **TaskForge**, a small command-line task tracker. By the end of Day 7 it should support adding, listing, completing, and exporting tasks, with data stored in JSON. Week 5 will engineer and test this project properly.

## Outcomes
- Choose appropriately between lists, tuples, sets, and dictionaries.
- Write functions with clear parameters, return values, and scope.
- Use comprehensions, unpacking, sorting, and standard iteration tools.
- Handle expected errors with specific exceptions and useful messages.
- Organise code into modules and use `if __name__ == "__main__":`.
- Read and write text, JSON, and CSV safely using `pathlib` and context managers.
- Understand iterables, iterators, generators, and lazy processing.
- Add practical type hints without treating them as runtime validation.
- Build a working CLI tool with `argparse`.

## Starting assumptions
The learner already knows programming fundamentals from C/DSA and basic Python. Do not spend a whole session on `print`, primitive types, or elementary loops. Use C comparisons only where they clarify Python's model; do not teach Python as “C with different syntax”.

## Seven-day map
| Day | Focus | TaskForge milestone |
|---|---|---|
| 1 | Python data model and built-in collections | In-memory task records and filtering |
| 2 | Functions, scope, comprehensions and idioms | Reusable task operations |
| 3 | Exceptions, validation and defensive input handling | Reliable input validation |
| 4 | Modules, imports, CLI arguments and project layout | `argparse` command structure |
| 5 | Files, pathlib and JSON persistence | Save/load tasks |
| 6 | CSV, iterators, generators and type hints | Export and stream tasks |
| 7 | Integration, documentation and challenge | Working TaskForge CLI v1 |

## Daily 90-minute format
- 25 min lecture and worked examples
- 15 min guided demonstration
- 35 min implementation practice
- 10 min retrieval quiz
- 5 min evidence / reflection

## Setup
Use the Python 3 version already installed. In PowerShell:
```powershell
py --version
py -c "import sys; print(sys.executable)"
```
Create a project folder:
```powershell
New-Item -ItemType Directory -Force "$HOME	askforge"
Set-Location "$HOME	askforge"
```
No third-party package is needed this week. The project uses only the Python standard library. Do not install packages globally just because a tutorial tells you to.

## Project specification: TaskForge
Build a local CLI task tracker with:
- `add`: create a task with title and optional priority;
- `list`: list tasks, optionally filter by status or priority;
- `done`: mark a task complete by ID;
- `export`: export tasks to CSV;
- JSON persistence between runs;
- helpful error messages for invalid input or missing data file;
- deterministic IDs (integer counter or UUID; choose and explain);
- clear separation between data operations and CLI parsing.

The interface can be:
```powershell
py -m taskforge add "Read Python docs" --priority high
py -m taskforge list
py -m taskforge done 1
py -m taskforge export tasks.csv
```
Exact design choices are part of the exercise. Week 5 will add tests, logging, packaging and stronger project engineering.

## Assessment
- Daily code evidence or short explanation.
- Week quiz: 21 questions, suggested pass target 16/21.
- TaskForge v1: all four commands work; data persists; CSV export opens correctly; invalid input does not crash with an unexplained traceback.
- Learner can explain design choices and trace one command from CLI parsing to persistence.

## Python style expectations
- Prefer clear names over clever one-liners.
- Keep functions focused.
- Use `with` for file handling.
- Catch specific exceptions; do not hide every problem with `except Exception:`.
- Do not use mutable default arguments.
- Do not use `eval` for parsing user input.
- Use `pathlib.Path` for filesystem paths.
- Add type hints where they clarify interfaces.
- Follow PEP 8 reasonably; perfection is not the goal.

## Core resources
- Python Tutorial: https://docs.python.org/3/tutorial/
- Data structures: https://docs.python.org/3/tutorial/datastructures.html
- Errors and exceptions: https://docs.python.org/3/tutorial/errors.html
- Modules: https://docs.python.org/3/tutorial/modules.html
- Input and output: https://docs.python.org/3/tutorial/inputoutput.html
- argparse: https://docs.python.org/3/library/argparse.html
- pathlib: https://docs.python.org/3/library/pathlib.html
- typing: https://docs.python.org/3/library/typing.html
