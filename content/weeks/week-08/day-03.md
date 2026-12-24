# Day 3 — Trace One Behaviour End-to-End

**Target time:** 90 minutes

## Learning goals
- Trace one user-visible behaviour from input to output.
- Follow function calls, data transformations and error handling.
- Use search and IDE navigation efficiently.
- Record a trace that another developer can verify.

## Lecture (20 min)
### 1. Pick a narrow behaviour
Examples:
- a CLI command that lists records;
- an HTTP endpoint that returns one resource;
- a parser that validates a configuration file;
- a function that transforms input data.

Avoid tracing the entire application. Choose one path that crosses a few meaningful boundaries.

### 2. Start at the boundary
Find where input enters. Follow:
1. argument, request or event parsing;
2. validation and normalisation;
3. application/business logic;
4. data access or external call;
5. result transformation;
6. response, output or side effect.

### 3. Search by symbol
Use IDE “go to definition”, “find references” and call hierarchy. In the terminal:
```powershell
Select-String -Path (Get-ChildItem -Recurse -Filter *.py).FullName -Pattern "target_function"
```
Do not assume a function with a familiar name is the one used by the active path. Confirm callers.

### 4. Track data, not just function names
Record the shape of important values as they cross boundaries. Note where types, keys, defaults or exceptions change.

## Guided work (40 min)
1. Choose one behaviour.
2. Find its entry point.
3. Trace at least four meaningful steps or boundaries.
4. Identify one validation step and one error path.
5. Confirm the trace using tests, logs or a debugger where practical.

## Independent exercise (20 min)
Write `execution-trace.md` using:
- user action/input;
- file and symbol;
- input shape;
- transformation;
- next call;
- output/side effect;
- evidence and unresolved questions.

## Exit check (10 min)
Why is “I found a function with the right name” insufficient? What data shape changes along your trace? Where does an error become user-visible?

## Evidence
Include exact file paths and function names. A short verified trace is better than a speculative diagram of the whole codebase.

## References
- Python debugger (`pdb`): https://docs.python.org/3/library/pdb.html
- VS Code debugging: https://code.visualstudio.com/docs/editor/debugging
