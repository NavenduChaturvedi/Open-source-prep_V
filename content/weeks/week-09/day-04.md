# Day 4 — Make the Smallest Correct Change

**Target time:** 90 minutes

## Learning goals
- Use the reproduction and failing test to guide a minimal fix.
- Follow local style and architecture.
- Avoid unrelated refactoring and scope creep.
- Handle edge cases and errors consistently with the project.

## Lecture (20 min)
### 1. Understand the cause before editing
Use the Week 8 execution trace and Day 2 reproduction. Identify the earliest confirmed divergence. Read nearby code and tests. If the cause is still uncertain, investigate further instead of guessing.

### 2. Minimal does not mean careless
A small change should still:
- address the root cause;
- preserve existing contracts;
- handle relevant edge cases;
- fit existing naming and error-handling conventions;
- be covered by a test.

Do not rewrite an entire module to fix one branch.

### 3. Keep scope disciplined
Avoid unrelated formatting, dependency upgrades, renaming and cleanup. Separate follow-up ideas from the current fix. Smaller diffs are easier to review and revert.

### 4. Review the diff as a maintainer
```powershell
git status --short
git diff --check
git diff
```
Look for accidental files, debug prints, secrets, changed fixtures, generated artifacts and unrelated edits.

## Guided work (40 min)
1. Implement the smallest fix that makes the regression test pass.
2. Run the focused test.
3. Run related tests.
4. Inspect edge cases suggested by the issue and neighbouring code.
5. Review the complete diff for scope and project conventions.

## Independent exercise (20 min)
Write `change-summary.md`: root cause, files changed, why the fix is minimal, behaviour preserved, and known limitations.

## Exit check (10 min)
Why should you avoid unrelated refactoring? What is the difference between a symptom fix and a root-cause fix? What should a clean diff contain?

## Evidence
The new regression test passes, and the diff contains only necessary files.

## References
- Git diff documentation: https://git-scm.com/docs/git-diff
- GitHub about pull requests: https://docs.github.com/en/pull-requests
