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

## Expanded teaching module — Test design and refactoring for testability

Use a practical test pyramid: many fast unit tests for pure rules; component tests for operations plus storage; fewer CLI tests for argument parsing, output and exit codes. The goal is meaningful coverage, not a huge end-to-end test for every input.

Make dependencies visible. A function that secretly reads a hard-coded home-directory file is difficult to test. Pass a `store_path` parameter so a test can use `tmp_path / "tasks.json"`. This is a simple form of dependency injection. Extract task rules from terminal input/output so they can be tested without launching a shell.

Plan edge cases before coding: empty list, one/many tasks, unknown ID, already-completed task, whitespace title, invalid priority, missing file, malformed JSON, wrong JSON shape and CSV fields with quotes/commas. Coverage measures which lines ran, not whether assertions proved correctness. Avoid machine-specific absolute paths, timestamps and shared mutable global state. Exercise: refactor one mixed CLI/business function, test its core logic independently and keep one CLI test to prove wiring remains correct.

## Deep dive — Testability is often a design signal

Code is difficult to test when it mixes unrelated responsibilities or reaches into hidden global state. Refactoring for testability usually means making dependencies explicit and keeping core logic separate from input/output. The goal is not to make every function accept twelve parameters; it is to make important behaviour controllable and observable.

### Hidden dependencies make tests unpredictable

Consider a function that reads a hard-coded file path, checks the system clock, prints output and sends an HTTP request. A test must now control four unrelated things. A better design moves those effects to the boundary and keeps the central rule pure where possible.

```python
def is_overdue(task, today):
    return not task["done"] and task["due_date"] < today
```

The function receives `today` rather than reading the clock internally. Tests can supply a fixed date. The CLI or service layer obtains the real date and passes it in. This makes the rule deterministic.

### Dependency injection without a framework

```python
def export_tasks(tasks, writer):
    for task in tasks:
        writer.writerow({"id": task["id"], "title": task["title"]})
```

The function receives a writer instead of opening a hard-coded file itself. A test can pass a `csv.DictWriter` backed by `io.StringIO`; the real application can pass one backed by a file. This is ordinary parameter passing, not a complicated dependency-injection framework.

### Unit, integration and end-to-end tests

- **Unit test:** checks a small function or component in isolation, such as filtering tasks.
- **Integration test:** checks that components work together, such as storage plus JSON serialization.
- **End-to-end test:** exercises a user-visible path, such as invoking `taskforge add` and then `taskforge list`.

Most tests should be fast and focused. A smaller number of integration/end-to-end tests provide confidence that the layers connect correctly. The familiar test-pyramid picture is a guideline, not a law that dictates an exact ratio.

### Edge cases are derived from boundaries

For a function that accepts a title, ask: what is the smallest valid input? What is invalid? Are spaces allowed? Is Unicode allowed? What happens with `None` or an unexpected type? For a collection: empty, one item, many items, duplicates, missing fields. For a file: missing, empty, malformed, valid but wrong schema, large. This is more systematic than inventing random tests.

### Avoid brittle assertions

If a CLI prints a complete sentence, test the important content or structured return code rather than every decorative space unless formatting is part of the contract. If a function returns a list, compare its meaningful values. Avoid asserting private helper calls unless the interaction itself is the behaviour under test.

### Refactor in safe increments

1. Add tests that capture current intended behaviour.
2. Make one small structural change.
3. Run the focused tests.
4. Run the full suite.
5. Review the diff for accidental behaviour changes.

Coverage tools can reveal unexecuted code, but they cannot tell whether assertions are meaningful. A test suite with 100% line coverage can still miss incorrect results, data loss and permission failures.

**Exercise:** refactor one TaskForge function that directly opens a file so its core transformation can be tested without disk access. Keep one storage integration test to prove the real file boundary still works.

## Assigned lecture and learning resources

- **Primary video:** [freeCodeCamp — Pytest Tutorial: How to Test Python Code](https://www.youtube.com/watch?v=cHYq1MRoyI0). Revisit **00:29:49** fixtures, **00:41:10** parametrization and **00:55:24** mocking.
- **Supplementary video:** [Corey Schafer — Unit Testing with `unittest`](https://www.youtube.com/watch?v=6tNS--WetLI) for test design and regression-testing motivation.
- **Corey Schafer playlist:** [Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) — the playlist also includes a `unittest` lesson; use it only for general testing concepts, not as a substitute for the pytest-specific course.
- **Reference:** [pytest monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html), [pytest tmp_path](https://docs.pytest.org/en/stable/how-to/tmp_path.html).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
