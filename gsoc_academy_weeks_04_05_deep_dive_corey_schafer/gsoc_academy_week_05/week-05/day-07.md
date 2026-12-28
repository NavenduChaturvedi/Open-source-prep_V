# Day 7 — TaskForge v2 integration and weekly assessment

## Today’s target
Integrate the week's engineering improvements and demonstrate that another developer can run the project.

## Lecture / integration briefing (30 min)

### TaskForge v2 checklist
Before calling the project complete, verify:

**Environment**
- `.venv` is local and ignored by Git.
- Dependencies are documented.
- Setup commands work from a fresh environment.

**Structure**
- CLI concerns are not tangled with core task rules.
- Storage logic has a clear boundary.
- No unnecessary framework or dependency was introduced.

**Reliability**
- Invalid input produces a useful response.
- Missing and malformed files have deliberate behaviour.
- Corrupt user data is not silently overwritten.
- Logging is useful and restrained.

**Tests**
- Normal task operations are covered.
- Edge cases and failure paths are covered.
- Temporary paths isolate file tests.
- Tests pass repeatedly from the project root.

**Documentation**
- README has setup, usage, test and data-location instructions.
- Known limitations are stated honestly.

### Suggested test run

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m taskforge --help
.\.venv\Scripts\python.exe -m taskforge list
git status --short
```

Adjust the module command if your package name differs.

## Integration exercise (25 min)

Complete the TaskForge v2 acceptance criteria from `overview.md`. Fix the highest-impact gap first. Do not add features just to make the project look bigger.

Create `QUALITY_REPORT.md` containing:
1. environment and Python version;
2. dependency installation command;
3. test command and exact result;
4. behaviours tested;
5. one known limitation;
6. one design decision you made and why.

## Weekly quiz (25 min)

Complete `quiz-week-05.json` after finishing the integration work. Answer without looking at `revision.md`. Review explanations only after submission/marking.

## Final review (10 min)

Compare TaskForge v1 and v2:
- What became easier to test?
- Which bug or edge case is now handled deliberately?
- What would confuse a new contributor?
- What did you choose not to build, and why?

## Evidence to keep

- TaskForge repository link or local repository path;
- project tree;
- README and `QUALITY_REPORT.md`;
- full pytest output;
- one example test for validation and one for persistence;
- short note describing the most useful debugging lesson.

## Exit check
Could a developer who has never seen your laptop set up, run and test TaskForge using only your README?

## Expanded teaching module — TaskForge v2 integration and weekly assessment

A project is ready to hand off when another developer can recreate the environment, understand the design, run it and verify its behaviour. Acceptance criteria: fresh setup works; interpreter/dependencies are correct; CLI, business rules and storage have clear boundaries; invalid input is handled; missing and malformed data differ; tests cover important normal/failure paths; tests do not touch personal data; README explains setup, usage, tests and data location.

Run a clean handoff check: recreate `.venv`, install documented development dependencies, run the full suite, run `python -m taskforge --help`, execute add/list/filter/done/export using a temporary data file, then repeat in a new process. Inspect `git status --short` for generated files. Create `QUALITY_REPORT.md` with Python version, exact setup commands, exact test command/result, behaviours tested, one known limitation and one design decision with its rationale. Report failures honestly; “all tests pass” is evidence only if the command was actually run.

## Deep dive — TaskForge v2 is a release candidate, not a pile of completed checkboxes

The final integration day should simulate handing a small software project to another developer. A project is not finished because the author can run it from an already-configured terminal. It is finished when its behaviour is coherent, its failure modes are understandable, its tests are repeatable and another person can follow the setup instructions.

### Run the application from a clean state

Use a fresh virtual environment and install dependencies from the documented project configuration. Then run the help command, add a task, list tasks, filter tasks, mark one complete, export data and restart the application. Confirm the data survives restart. If one command works only from a particular working directory, document or fix that assumption.

### Use a release checklist

- [ ] Package launches with `python -m taskforge`.
- [ ] `--help` and each subcommand show useful usage.
- [ ] Invalid arguments are rejected before business logic runs.
- [ ] Task validation rejects blank titles and unsupported priorities.
- [ ] Storage distinguishes missing data from malformed data.
- [ ] JSON writes use UTF-8 and a documented path.
- [ ] CSV import/export handles quoted commas correctly.
- [ ] Logs contain useful operational context without secrets.
- [ ] Tests use temporary directories and do not modify real user data.
- [ ] README setup instructions work in a fresh environment.
- [ ] `.venv`, caches and generated user data are not committed.

### Run tests at more than one level

First run focused unit tests for the function you changed. Then run the complete suite. Finally, perform a manual end-to-end smoke test using a temporary data directory. A passing unit suite does not guarantee that the CLI parser, module entry point and storage path are wired correctly.

### Inspect the repository as a maintainer would

```powershell
git status --short
git diff --check
git diff --stat
python -m pytest -q
```

Review the diff, not just the test result. Look for accidental data files, debug prints, hard-coded local paths, secrets, unused imports and broad exception handlers. Confirm the README describes the actual commands, not an earlier version of the project.

### Write a useful hand-off note

A maintainer-facing note should explain what TaskForge does, how to set it up, how to run tests, known limitations and any design decisions that are not obvious from the code. If a test is skipped or a feature is incomplete, say so. Do not claim that something is tested when it was only run manually.

### Retrospective

Identify one bug that was caught by a test, one design choice that made the project easier to extend, and one limitation you would address next. Open-source work depends on this habit of communicating evidence and limitations clearly.

**Definition of done:** a clean checkout can be set up using the README, all tests pass in the intended interpreter, core user journeys work, data survives restart, and the repository contains no machine-specific environment or private user data.

## Assigned lecture and learning resources

- **Review video library:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) for targeted review of modules, files, exceptions and virtual environments.
- **Testing review:** [freeCodeCamp — Pytest Tutorial](https://www.youtube.com/watch?v=cHYq1MRoyI0), especially fixtures and parametrization.
- **Primary activity:** run the clean-checkout release checklist and record test evidence. No new lecture is required.

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
