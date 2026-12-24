# Week 7 Revision — SQL and Python Integration

## Schema design
- Model actual application needs; do not create tables for hypothetical features.
- Primary keys identify rows; unique constraints protect natural-key uniqueness.
- Use `NOT NULL`, `CHECK`, `UNIQUE` and foreign keys to encode invariants.
- Many-to-many relationships use a junction table with a composite key.
- Normalise data when repeated values need independent querying/relationships.

## SQL
- `WHERE` filters rows before grouping; `HAVING` filters groups.
- `COUNT(*)` counts rows; `COUNT(column)` ignores nulls.
- Use `IS NULL`, not `= NULL`.
- Inner join keeps matching rows; left join preserves all left-side rows.
- A subquery can express aggregate comparisons clearly.
- Always define deterministic ordering when output order matters.

## Transactions and indexes
- A transaction makes a batch atomic: commit all or roll back.
- Constraints protect integrity even when application code has bugs.
- Indexes improve some reads but cost storage and write performance.
- Add indexes based on observed query patterns; inspect `EXPLAIN QUERY PLAN`.
- Upsert is useful when repeat imports should update existing records.

## Python sqlite3
- Use `sqlite3.connect()` and enable foreign keys when required.
- Use `row_factory` for convenient named-column access.
- Bind values with `?` placeholders and parameter tuples.
- Never interpolate user-provided values into SQL strings.
- Keep database access separate from CLI presentation and input parsing.

## Data import/export
- Parsing checks syntax; validation checks meaning and shape.
- Validate types, required fields and numeric ranges at the boundary.
- Import in a transaction; decide and document the invalid-row policy.
- Idempotent import can be repeated without creating duplicates.
- Use `csv` module, `newline=""`, UTF-8 and explicit headers.

## Testing checklist
- Temporary DB per test.
- Test constraints, retrieval, filters, sorting, rollback, duplicate import and CSV quoting.
- No live API dependency in database tests.
- Assert observable behaviour rather than exact SQL strings.

## Common mistakes
1. Building a giant generic ORM for a tiny CLI.
2. Storing lists as comma-separated text when they need relational queries.
3. Using f-strings in SQL.
4. Committing each imported row independently.
5. Adding indexes without a query-driven reason.
6. Treating valid JSON as valid application data.
7. Testing against a real personal database.
8. Forgetting `NULL` semantics and deterministic ordering.

## Glossary
- **Primary key:** column(s) uniquely identifying each row.
- **Foreign key:** constraint linking a row to a referenced row.
- **Junction table:** table representing a many-to-many relationship.
- **Constraint:** database rule that restricts valid data.
- **Transaction:** group of operations treated as one unit.
- **Rollback:** undo uncommitted changes in a transaction.
- **Index:** auxiliary structure that can accelerate lookups.
- **Upsert:** insert a row or update it when a uniqueness conflict occurs.
- **Parameterised query:** SQL statement whose values are bound separately.
- **Idempotent:** repeating an operation has the same intended end state.
