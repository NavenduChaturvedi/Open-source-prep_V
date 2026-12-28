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

## Expanded teaching module — Debugging with evidence

Debugging reduces uncertainty. Reproduce the bug with exact steps; state expected and observed behaviour; reduce to the smallest failing case; inspect values where reality first diverges; form one hypothesis; change one thing; rerun the same reproduction; then add a regression test.

A traceback is a call history. Start with the final exception line, then inspect relevant frames in your own code. The last line of your code shown is not automatically the root cause: an invalid value may have entered much earlier. Python's built-in debugger supports `breakpoint()`, then commands such as `n` (next), `s` (step into), `c` (continue), `p expression` (inspect) and `q` (quit).

Example: if `list --status open` shows completed tasks, inspect parsed arguments, then the collection passed to the filter, then the predicate for one task. An invariant might be `done is False`; a bug may compare a boolean to the string `"open"`. Exercise: introduce one controlled bug, reproduce it, capture evidence, fix it and write a regression test that fails before the fix.

## Deep dive — Debugging is a process of reducing uncertainty

Debugging is not randomly changing lines until the error disappears. It is a controlled investigation: reproduce the failure, collect evidence, form one hypothesis, test it, and keep or reject the hypothesis based on what happened.

### Read a traceback as a path

A traceback lists the call stack from the outermost call toward the line where the exception was raised. The final exception type and message are usually the first things to read, then inspect the relevant frames above it. Do not assume the last line shown is where the original mistake was made; a bad value may have been created much earlier and only failed later.

### Reproduce before editing

Write down the exact command, input file, working directory and expected versus actual result. If the bug cannot be reproduced, changing code is guesswork. Reduce the input to the smallest case that still fails. A 200-task JSON file may be reduced to two records, one of which has a missing `priority` field.

### Use a hypothesis table

| Observation | Hypothesis | Experiment |
|---|---|---|
| Task list is empty after restart | App reads a different path | Print the resolved data path before loading |
| `KeyError: 'priority'` | Stored record lacks the field | Inspect one parsed record and validate schema |
| Tests pass alone but fail together | Shared mutable state or test pollution | Run in different order; inspect fixtures and globals |

Change one thing at a time. If you change the path, parser and storage code together, you cannot tell which change fixed the problem.

### Use the debugger to inspect state

A debugger lets you pause execution, inspect variables and step through calls. In VS Code, set a breakpoint on the line before the failure, run the same input, inspect the task record and step into the storage function. In a terminal, Python's built-in `breakpoint()` can pause execution and enter the debugger. Remove temporary breakpoints before committing unless they are intentional.

### Example: a persistence bug

```python
def save_tasks(path, tasks):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(tasks, file)
    print("Saved!")
```

If the program prints `Saved!` but the next run finds no tasks, do not immediately blame JSON. Inspect the exact `path`, the current working directory if it is relative, and whether load and save use the same path. The bug may be that save writes `./tasks.json` while load reads `~/.taskforge/tasks.json`.

### Preserve evidence

A useful bug report includes reproduction steps, expected behaviour, actual behaviour, traceback, environment/interpreter version and relevant input (with secrets removed). This is exactly the information an open-source maintainer needs. Avoid screenshots of only the final error if the command and context matter.

**Exercise:** introduce one controlled bug in TaskForge (wrong path, missing key, wrong type), diagnose it without guessing, write the root cause in one sentence, fix it, and add a regression test so the same bug cannot silently return.

## Assigned lecture and learning resources

- **Primary video library:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU). Use the playlist's debugging / common mistakes and development-environment lessons as a guided walkthrough; pair the video with the debugging exercise below.
- **Supplementary:** [Python debugger (`pdb`)](https://docs.python.org/3/library/pdb.html) and [VS Code Python debugging](https://code.visualstudio.com/docs/python/debugging).
- **Practice:** reproduce the TaskForge failure before setting a breakpoint.

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
