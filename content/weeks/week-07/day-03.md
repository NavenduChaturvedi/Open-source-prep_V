# Day 3 — Transactions, Integrity and Indexes

**Target time:** 90 minutes

## Learning goals
- Use transactions to make multi-step imports atomic.
- Understand commit, rollback and common integrity failures.
- Choose indexes based on actual query patterns.
- Inspect query plans without treating every scan as a disaster.

## Lecture (20 min)
### 1. Why transactions matter
Imagine importing 100 repository records. If record 73 is malformed and the first 72 have already been committed, the catalogue is left half-updated. A transaction groups changes into one logical unit:
```sql
BEGIN;
-- insert/update the batch
COMMIT;
```
If something fails:
```sql
ROLLBACK;
```
SQLite's Python connection context manager can commit on successful exit and roll back when an exception escapes the block. Understand the exact transaction behaviour of the code you write; do not mix manual commits and context managers carelessly.

### 2. Integrity is a database responsibility too
Constraints protect data even if a bug exists in the CLI. Catch expected exceptions such as `sqlite3.IntegrityError` at an appropriate boundary, explain the problem, and avoid swallowing all exceptions.

### 3. Indexes
An index can speed up lookups and ordering but costs storage and makes writes more expensive. A unique constraint generally creates an index to enforce uniqueness.

Potential candidate:
```sql
CREATE INDEX idx_repositories_language_stars
ON repositories(language, stars DESC);
```
Would it help your common query? Maybe. Test with representative data and inspect:
```sql
EXPLAIN QUERY PLAN
SELECT full_name, stars
FROM repositories
WHERE language = 'Python'
ORDER BY stars DESC;
```
Do not add indexes to every column. A tiny local database may not benefit.

### 4. Upsert and repeatable imports
A unique `full_name` lets the app avoid duplicate rows. SQLite supports:
```sql
INSERT INTO repositories (full_name, stars, html_url)
VALUES (?, ?, ?)
ON CONFLICT(full_name) DO UPDATE SET
    stars = excluded.stars,
    html_url = excluded.html_url;
```
Use upsert only when updating an existing record is the intended product behaviour. Do not overwrite useful values with missing fields from a partial input record.

## Guided work (40 min)
1. Add constraints to your schema.
2. Write a function that imports a batch inside one transaction.
3. Force an invalid row halfway through a test batch and confirm the whole batch rolls back.
4. Run `EXPLAIN QUERY PLAN` before and after adding one justified index.
5. Test repeated import of the same record.

## Independent exercise (20 min)
Write a short `database-notes.md`: which operations are transactional, which constraints exist, and why you chose (or rejected) each index.

## Exit check (10 min)
What is the risk of committing each row separately? Why can an index make writes slower? What should happen if an import fails halfway through?

## Evidence
Commit the transaction test and query-plan notes.

## References
- SQLite transactions: https://www.sqlite.org/lang_transaction.html
- SQLite query planner: https://www.sqlite.org/queryplanner.html
- SQLite EXPLAIN QUERY PLAN: https://www.sqlite.org/eqp.html
