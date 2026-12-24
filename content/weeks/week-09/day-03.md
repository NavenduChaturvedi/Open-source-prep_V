# Day 3 — From Reproduction to a Regression Test

**Target time:** 90 minutes

## Learning goals
- Locate the test layer that should protect the behaviour.
- Write a test that fails for the reproduced bug.
- Assert observable behaviour rather than implementation details.
- Understand why a regression test should fail before the fix.

## Lecture (20 min)
### 1. Find the right test location
Use the Week 8 test map. Follow naming conventions, fixtures and nearby tests. Choose the narrowest test layer that exercises the affected contract:
- unit test for isolated logic;
- integration test for component interaction;
- end-to-end test only when the behaviour truly requires it.

### 2. Test the issue, not your proposed implementation
A regression test should express:
- input/setup;
- action;
- expected observable result.

Avoid asserting private helper call order unless that interaction is itself the public contract.

### 3. Red-green workflow
1. Add the test.
2. Run it against the unchanged code.
3. Confirm it fails for the expected reason.
4. Implement the fix later.
5. Confirm the test passes.
6. Run nearby tests to catch collateral regressions.

If the test passes before the fix, it may not cover the bug. Investigate rather than assuming success.

### 4. Keep tests deterministic
Avoid live network calls, current time, random values or shared mutable state unless controlled. Use the project's fixtures and test doubles.

## Guided work (40 min)
1. Find the closest existing test.
2. Add a regression test for the minimal reproduction.
3. Run only that test.
4. Confirm a meaningful failure.
5. Record why the failure demonstrates the reported behaviour.

If the issue is documentation-only, write a validation check or a precise review checklist instead of inventing a code test.

## Independent exercise (20 min)
Create `test-evidence.md` with test path/name, command, pre-fix result and what the assertion protects.

## Exit check (10 min)
Why should the new test fail before the fix? What is the risk of asserting implementation details? Why should a regression test be deterministic?

## Evidence
Keep the failing test change separate in your local diff so the red-green sequence is visible.

## References
- pytest getting started: https://docs.pytest.org/en/stable/getting-started.html
- pytest good practices: https://docs.pytest.org/en/stable/explanation/goodpractices.html
