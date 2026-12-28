# Day 7 — Integrate TaskForge v1

## Learning targets
Bring the week's concepts together into a coherent CLI tool, inspect the design, and prepare the codebase for Week 5 testing and engineering.

## Lecture (15 min)
Review the flow:
```text
PowerShell command
      |
      v
argparse (cli.py)
      |
      v
operations.py  <---->  storage.py
      |
      v
JSON data file
```
Keep responsibilities separate:
- CLI parses arguments and prints user-facing output.
- Operations implement task rules.
- Storage loads and saves data.
- `__main__.py` launches the CLI.

Do not put all logic in one 250-line `main()` function.

## Guided integration (35 min)
Complete the four commands:
```powershell
py -m taskforge add "Read Python docs" --priority high
py -m taskforge list
py -m taskforge list --status open
py -m taskforge done 1
py -m taskforge export tasks.csv
```
Minimum requirements:
- task IDs are unique within the data file;
- title is non-empty;
- priority is one of low/normal/high;
- list output is readable;
- done reports a missing ID clearly;
- data survives process restarts;
- CSV output has a header and correctly escaped fields;
- malformed JSON is reported without overwriting the file.

## Independent challenge (20 min)
Add one feature:
- delete a task by ID;
- filter by priority;
- sort by priority then ID;
- show a summary count by status and priority.

Choose one. Keep the feature focused and document its command syntax.

## Review and cleanup (10 min)
- Run `py -m taskforge --help`.
- Run help for each subcommand.
- Inspect the repository tree.
- Search for duplicated logic.
- Check that data files and virtual environments are not accidentally committed.
- Add a README with setup and examples.
- Run `git status` and inspect the diff before committing.

## Exit check (10 min)
Explain, without reading the code:
1. How does `add` get from command line to JSON file?
2. Why are operations separate from CLI parsing?
3. What happens when the JSON file is missing or malformed?
4. What is the difference between a list and a generator in your implementation?

## Evidence
Submit:
- source tree;
- README;
- sample JSON and CSV;
- terminal transcript showing all four commands;
- one paragraph describing a design decision and one known limitation.

## Week 5 preview
Next week we will improve TaskForge as a software project: virtual environments, dependencies, project configuration, debugging, logging, pytest, fixtures, edge cases, and testable design. Do not add a framework or database yet.

## Expanded teaching module — Integrating TaskForge v1

Trace a command end to end: shell starts Python; `-m taskforge` executes `__main__.py`; the entry point calls the CLI; argparse parses the command; the CLI calls operations; operations validate and apply task rules; storage loads/saves JSON; the CLI reports the outcome. This trace is a debugging map. If a priority is accepted incorrectly, locate validation ownership. If data is saved in the wrong folder, inspect the path passed to storage.

Define observable acceptance criteria before polishing: IDs are unique; blank titles are rejected; priorities are constrained; list filtering is correct; missing IDs produce a useful message; CSV is valid; and changes survive a new process. Run help, add, list, filter, done and export using a temporary data file. Inspect `git status --short` to ensure `.venv`, generated data and exports are not committed. Handoff exercise: write a short quality note with setup commands, usage, data location, known limitation and one design decision.

## Deep dive — Integrate by following the data through the whole application

A working collection of modules is not yet a working application. Integration means checking that each layer agrees on the same data contract and that a real user path works from command line to persisted data and back again.

### Trace one complete user journey

Take this command:

```powershell
py -m taskforge add "Read contribution guide" --priority high
```

The path should be:

1. `__main__.py` invokes the CLI entry point.
2. `argparse` validates the command shape and converts the priority argument into a string value from the allowed choices.
3. The CLI calls an operation such as `add_task(...)` with explicit arguments.
4. The operation validates the title and priority and constructs a task record with a unique ID.
5. The storage layer loads existing tasks, appends the new record and saves the updated list.
6. The CLI prints a success message only after persistence succeeds.

Now trace `list` in reverse: storage loads JSON; operations filter/sort the records; CLI formats them for display. If a layer is doing another layer's job, note it and decide whether to refactor now or record it for later.

### Define the boundaries before wiring modules

Agree on function signatures such as `load_tasks(path) -> list[Task]`, `save_tasks(path, tasks) -> None`, and `add_task(tasks, title, priority) -> list[Task]` or an explicitly documented mutation contract. Avoid having one function sometimes mutate its input and sometimes return a new list. Consistent contracts make integration predictable.

### Test the vertical slice

A vertical-slice test covers one complete feature through several layers. For TaskForge:

- create a temporary data directory;
- invoke the CLI with an injected argument list or a subprocess;
- verify the command returns a successful exit code;
- read the JSON file and verify the task record;
- run the list command and verify the task appears.

Use temporary storage so tests never overwrite a real user's tasks. Keep unit tests for individual rules and add a smaller number of end-to-end checks for the most important workflows.

### Diagnose integration failures by layer

- `ModuleNotFoundError`: inspect the package layout, interpreter and working directory.
- `argparse` usage error: inspect command syntax and parser configuration.
- `KeyError`: inspect the data shape and required fields at the boundary.
- JSON decode error: inspect the actual file contents; do not erase it automatically.
- Success message but no saved task: success was probably printed before persistence completed, or the app wrote to a different path than expected.

### Definition of done

TaskForge v1 is complete when a new user can follow the README, create a task, list it, filter it, mark it complete, export it, and restart the program without losing saved data. The code should be split by responsibility, errors should be understandable, and the core functions should be independently testable.

**Evidence to submit:** a project tree, sample terminal session, example JSON file, one unit test for task filtering, one persistence test using a temporary directory, and a short note explaining one design decision you made.

## Assigned lecture and learning resources

- **Review playlist:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU). Revisit only the entries corresponding to the concepts used in your implementation: collections, functions, exceptions, modules, files and CSV.
- **Reference:** [Python tutorial](https://docs.python.org/3/tutorial/) — use it to verify details, not as a replacement for the integration exercise.
- **No new long lecture is required today:** the main learning activity is integrating and testing TaskForge end to end.

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
