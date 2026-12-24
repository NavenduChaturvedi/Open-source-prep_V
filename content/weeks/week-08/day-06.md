# Day 6 — Debug One Behaviour, Safely

**Target time:** 90 minutes

## Learning goals
- Reproduce an observable behaviour before changing anything.
- Use logs, breakpoints and a minimal input to locate a cause.
- Distinguish symptoms from root causes.
- Avoid making speculative edits in an unfamiliar project.

## Lecture (20 min)
### 1. Reproduction first
Write down:
- exact command or action;
- input and relevant environment;
- expected result;
- actual result;
- whether the result is repeatable.

If you cannot reproduce a reported bug, say so. Do not invent certainty.

### 2. Narrow the search
Use the Day 3 trace. Find the earliest point where actual state diverges from expected state. Inspect values at boundaries. A traceback's final line is often the symptom; read the full stack to understand the path.

### 3. Debugging tools
Use:
- targeted logs;
- breakpoints and step-over/step-into;
- debugger variable inspection;
- minimal test input;
- existing tests as regression probes.

Avoid logging credentials, tokens or personal data.

### 4. Keep the repository clean
Before and after investigation:
```powershell
git status --short
git diff
```
Do not mix unrelated formatting or refactoring into a debugging experiment. If you make a temporary change, record and revert it deliberately.

## Guided work (40 min)
1. Re-run the chosen behaviour from a clean baseline.
2. Identify a non-sensitive input that exercises the path.
3. Use a debugger or focused logs to inspect two or more boundaries.
4. Record the earliest confirmed divergence or state why no defect was found.
5. Find an existing test that covers the path, or note the gap.

## Independent exercise (20 min)
Write a short investigation note: reproduction, observations, likely cause (label confidence), evidence, and next verification step. Do not submit an unrequested fix.

## Exit check (10 min)
Why should reproduction precede a fix? What is the difference between a symptom and a root cause? What should you do when you cannot reproduce a report?

## Evidence
Save a minimal reproduction or a clear statement of what prevented reproduction. Include the exact relevant test or command.

## References
- Python logging: https://docs.python.org/3/library/logging.html
- VS Code debugging: https://code.visualstudio.com/docs/editor/debugging
