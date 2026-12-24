# Day 5 — Tests: Discover the Project's Safety Net

**Target time:** 90 minutes

## Learning goals
- Find the test framework and test layout.
- Understand fixtures, mocks and test data.
- Run a narrow test before a broad suite.
- Connect tests to the behaviour they protect.

## Lecture (20 min)
### 1. Find the test architecture
Look for:
- test directories and naming conventions;
- test configuration;
- fixtures and factories;
- unit, integration and end-to-end tests;
- mocks/fakes and recorded fixtures;
- coverage and CI configuration.

### 2. Run progressively
A sensible sequence:
1. inspect documented test instructions;
2. run one focused test or test file;
3. run the relevant test module;
4. run the broader suite if setup and time permit.

Record environment and command. A failure caused by missing optional services is different from a code regression.

### 3. Read tests as executable documentation
Tests reveal edge cases and intended behaviour, but they can also be incomplete or stale. Compare tests with public docs and current implementation.

### 4. Understand test doubles
A mock replaces a collaborator and can verify interaction. A fake provides a lightweight working implementation. A fixture supplies repeatable setup/data. Do not mock everything; excessive mocking can test the test's assumptions rather than real behaviour.

## Guided work (40 min)
1. Identify the test runner and configuration.
2. Find tests for the behaviour traced on Day 3.
3. Read one fixture and one test double.
4. Run the narrowest relevant test.
5. Run a broader test group if feasible; record skips, failures and environment limitations.

## Independent exercise (20 min)
Create `test-map.md`: behaviour, test file, test name, setup/fixture, assertion, and any untested edge case you noticed.

## Exit check (10 min)
What does a fixture provide? Why start with a narrow test? What evidence distinguishes a product failure from an environment/setup failure?

## Evidence
Save exact test commands and concise outcomes. Do not claim the full suite passes if you only ran one test.

## References
- pytest documentation: https://docs.pytest.org/en/stable/
- unittest.mock: https://docs.python.org/3/library/unittest.mock.html
