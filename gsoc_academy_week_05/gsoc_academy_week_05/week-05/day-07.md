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
