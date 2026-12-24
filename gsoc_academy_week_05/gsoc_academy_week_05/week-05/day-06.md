# Day 6 — Test design and refactoring for testability

## Today’s target
Make TaskForge's core logic testable without having to simulate every terminal interaction.

## Lecture (45 min)

### 1. The test pyramid, practically
For a small CLI:
- **Unit tests** check pure functions and domain rules quickly.
- **Component tests** check persistence and service behaviour together.
- **CLI tests** check argument parsing and user-visible output.

You do not need a huge number of end-to-end tests. Put most tests around important domain and storage behaviour, with a smaller set around command-line wiring.

### 2. Separate responsibilities
A useful direction of dependency is:

```text
cli.py  ->  service.py  ->  storage.py
              |
           models.py
```

- `cli.py`: parse arguments, call services, display results, choose exit codes.
- `service.py`: task operations and business rules.
- `storage.py`: read/write JSON.
- `models.py`: task representation and validation, if useful.

Do not split files merely to match a diagram. Split when a module has a clear responsibility or the current code is hard to test.

### 3. Make core functions accept dependencies
A service function that accepts a storage path is easier to test than one that secretly reads a hard-coded global file:

```python
def add_task(title, priority, store_path):
    tasks = load_tasks(store_path)
    ...
    save_tasks(store_path, tasks)
```

A later design might pass a storage object, but a path parameter is enough for this project.

### 4. Test edge cases systematically
For TaskForge, consider:
- empty task list;
- one task and multiple tasks;
- unknown task ID;
- marking an already-completed task done;
- blank/whitespace title;
- invalid priority;
- missing data file;
- malformed JSON;
- valid JSON with the wrong top-level shape;
- export to a path whose parent does not exist;
- CSV fields containing commas or quotes.

For each, decide the expected behaviour before writing the test.

### 5. Avoid brittle tests
Prefer asserting a meaningful part of output over exact timestamps or platform-specific absolute paths. Avoid relying on test execution order or shared mutable global state.

### 6. Coverage is a clue, not a trophy
A high coverage percentage does not prove the program is correct. A test can execute a line without checking the result. Prioritise important behaviours and failure modes over chasing 100%.

## Guided practice (20 min)

1. Identify one TaskForge function that mixes CLI input/output with domain logic.
2. Extract the core operation into a function that accepts explicit inputs.
3. Add a test for the extracted function.
4. Add one persistence failure test.
5. Add one CLI-level test for a successful command and one for an invalid command, using `capsys` or a subprocess only if needed.

## Independent exercise (15 min)

Create a short test matrix with at least 10 cases. For each case, list input/state, expected result, and the test function that covers it. Make sure the matrix includes both happy paths and failures.

## Review / evidence (10 min)

Run the complete suite twice. It should pass both times and should not depend on leftover files from the previous run.

## Exit check
What is the practical difference between a test that executes code and a test that verifies behaviour?
