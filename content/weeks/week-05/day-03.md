# Day 3 — Debugging with evidence

## Today’s target
Replace random edits with a repeatable debugging process.

## Lecture (45 min)

### 1. Read the traceback from the bottom
A traceback shows the call path that led to an exception. The final lines normally contain the exception type and message. Start there, then inspect the relevant application frames above it.

Do not assume the last line of your own code shown is automatically the root cause. The bad value may have entered several calls earlier.

### 2. A disciplined debugging loop
1. Reproduce the bug reliably.
2. Record the exact input and observed output.
3. State the expected behaviour.
4. Reduce the case to the smallest failing example.
5. Inspect values at the boundary where reality diverges from expectation.
6. Form one hypothesis.
7. Change one thing and rerun the reproduction.
8. Add a regression test so the bug stays fixed.

Changing five unrelated lines at once destroys evidence.

### 3. Use the debugger
Python's built-in debugger is `pdb`. You can place:

```python
breakpoint()
```

at a useful line, then run the program. Common commands:
- `n`: execute the next line;
- `s`: step into a function;
- `c`: continue;
- `p expression`: print an expression;
- `l`: show nearby source;
- `q`: quit.

Remove temporary breakpoints before committing.

### 4. Debug a TaskForge persistence failure
Suppose TaskForge crashes when its JSON file contains:

```json
{"tasks": [
```

Ask:
- What exact exception is raised?
- Which layer reads the file?
- Should malformed user data crash the whole program?
- Should the app report a helpful error, recover with an empty store, or preserve the broken file for manual repair?

Do not silently overwrite corrupt user data. A safe first version may report a clear error and leave the file untouched.

### 5. Boundary thinking
Many bugs occur at boundaries:
- empty string vs whitespace-only title;
- missing file vs empty file;
- valid JSON with wrong shape;
- integer ID vs string ID;
- unknown priority;
- duplicate completion;
- unexpected encoding.

A good bug report includes a minimal input, exact command, actual result and expected result.

## Guided practice (20 min)

Introduce one controlled bug in a copy/branch of TaskForge:
- make a function return the wrong value for an empty task list; or
- make a JSON read path assume a key always exists.

Reproduce it, inspect it with a breakpoint or targeted diagnostic, fix it, and write a regression test.

Do not corrupt your only copy of the project.

## Independent exercise (15 min)

Create `docs/bug-report-example.md` with:
- title;
- environment;
- reproduction steps;
- expected result;
- actual result;
- traceback or output;
- root cause;
- fix;
- regression test name.

Use a real issue you encountered, not an invented generic report.

## Review / evidence (10 min)

Explain the difference between reproducing a bug and guessing its cause.

## Exit check
Why should a bug fix normally include a regression test?
