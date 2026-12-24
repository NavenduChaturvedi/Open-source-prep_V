# Day 5 — Validation: Run the Right Checks

**Target time:** 90 minutes

## Learning goals
- Run focused and broader checks in the correct order.
- Interpret failures accurately.
- Verify formatting, linting, typing and tests when required.
- Prepare a clean branch and reproducible evidence.

## Lecture (20 min)
### 1. Follow project instructions
Use the repository's documented commands and CI configuration. Do not invent a new toolchain for a small contribution.

### 2. Progressive validation
A practical order:
1. new regression test;
2. affected test module;
3. related test suite;
4. formatter/linter/type checker required by the project;
5. broader suite if practical;
6. build or docs checks when relevant.

Record exactly what ran. “Tests pass” is misleading if only one test was executed.

### 3. Interpret failures
Classify each result:
- caused by your change;
- pre-existing failure;
- environment/setup issue;
- flaky or nondeterministic;
- optional integration service unavailable.

Do not hide or casually dismiss failures. Re-run only when there is a reason, and report unresolved failures honestly.

### 4. Final branch hygiene
Check:
```powershell
git status --short
git diff --check
git diff --stat
git diff
```
Ensure you are on the intended feature branch and have not included unrelated local files.

## Guided work (40 min)
Run the project's relevant checks. Record command, working directory, result and any failure. Fix issues caused by your change. Do not modify unrelated code merely to make every check green.

## Independent exercise (20 min)
Complete `test-evidence.md` with a validation table. Include exact commands and distinguish focused checks from full-suite checks.

## Exit check (10 min)
Why run the focused test first? How should you report a pre-existing failure? Why inspect `git diff --check` and `git status`?

## Evidence
A clean, reviewable diff and an accurate test record.

## References
- GitHub Actions: https://docs.github.com/en/actions
- Git diff check: https://git-scm.com/docs/git-diff
