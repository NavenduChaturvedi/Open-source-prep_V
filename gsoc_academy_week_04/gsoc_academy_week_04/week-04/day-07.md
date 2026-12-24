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
