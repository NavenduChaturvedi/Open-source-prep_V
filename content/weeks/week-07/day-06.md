# Day 6 — Testing Database Code

**Target time:** 90 minutes

## Learning goals
- Test database behaviour rather than implementation details.
- Use temporary databases and isolated fixtures.
- Cover constraints, transactions, imports and query edge cases.
- Keep tests deterministic and independent of the live GitHub API.

## Lecture (20 min)
### 1. Every test gets an isolated database
Use pytest's `tmp_path` fixture to create a database file for a test. Initialise the schema in that file. Never let tests mutate your personal RepoShelf database.

### 2. Test observable behaviour
Useful tests:
- initialisation creates expected tables;
- duplicate `full_name` follows your chosen upsert policy;
- negative star counts are rejected;
- a failed batch does not leave partial rows;
- parameterised filters return the right records;
- CSV output contains stable headers and correctly escaped values;
- empty input and optional fields behave correctly.

### 3. Test without network calls
RepoShelf should import files. It should not need to call GitHub during tests. Week 6's API client can be tested separately with mocks; Week 7 tests should use fixture records.

### 4. Avoid brittle assertions
Assert returned values and database state, not the exact SQL whitespace or internal helper call sequence. Keep fixtures small but representative.

## Guided work (40 min)
Create pytest tests for:
1. schema initialisation;
2. insert and retrieve;
3. list filtering and ordering;
4. invalid record rejection;
5. transaction rollback on a bad record;
6. duplicate import;
7. CSV export with commas and quotes.

## Independent exercise (20 min)
Run the complete suite from a clean checkout. Fix tests that depend on execution order, network access or an existing local database.

## Exit check (10 min)
Why is a temporary database better than reusing your development DB? Which test proves atomic import? Why should tests avoid live API requests?

## Evidence
Commit tests and paste the test command/result into your project README.

## References
- pytest fixtures: https://docs.pytest.org/en/stable/how-to/fixtures.html
- pytest tmp_path: https://docs.pytest.org/en/stable/how-to/tmp_path.html
- pytest parametrization: https://docs.pytest.org/en/stable/how-to/parametrize.html
