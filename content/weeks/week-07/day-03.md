# Week 7, Day 3 — Indexes and query plans — make the database show its work

**Session target:** 90 minutes  
**Goal:** Create useful indexes, understand B-tree and hash concepts, and verify whether a query uses them.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## An index is an additional structure

Imagine a library catalogue. Without an index, finding a book may require inspecting every entry. An index stores search keys in an organised structure that helps locate matching rows. A database index is not a magical speed switch: it consumes storage, must be updated when rows change, and helps only when its ordering and key structure match the query.

B-tree indexes are common because they support equality and range comparisons and keep keys ordered. Hash indexes are designed around equality lookup and do not naturally support ordered range scans. Real database engines provide additional index types for specialised data. Do not claim all indexes are B-trees or that one index type is best for every workload.

## Single-column and composite indexes

If a common query is `WHERE repository_id = ?`, an index on `repository_id` may help. If the query often filters by both `repository_id` and `fetched_at`, a composite index `(repository_id, fetched_at)` may be more useful. The left-most column matters because a composite index is ordered first by its first key, then by the next key to break ties. An index on `(repository_id, fetched_at)` is not equivalent to one on `(fetched_at, repository_id)`.

```sql
CREATE INDEX idx_snapshot_repo ON snapshots(repository_id);
CREATE INDEX idx_snapshot_repo_time
    ON snapshots(repository_id, fetched_at);
```

Do not add every possible index. Each index costs disk space and adds work to inserts, updates and deletes. Start from actual queries, measure them, and add the smallest index that supports a meaningful workload.

## Query plans are evidence

SQLite's `EXPLAIN QUERY PLAN` gives a high-level description of how SQLite plans to execute a query. You may see `SCAN` for scanning a table or index, and `SEARCH` when a subset is located using a constraint, often with an index. Exact output is for interactive debugging and may change between SQLite versions; do not write application logic that parses it.

```sql
EXPLAIN QUERY PLAN
SELECT stars, fetched_at
FROM snapshots
WHERE repository_id = 42
ORDER BY fetched_at DESC
LIMIT 10;
```

Run it before and after creating a suitable index. Record what changed. Also compare query timings, but do not confuse plan shape with a guaranteed runtime improvement for every dataset. On a tiny table, a full scan can be cheaper than using an index.

## Common index mistakes

- Indexing columns that are rarely filtered or joined.
- Creating duplicate or redundant indexes.
- Ignoring composite-column order.
- Expecting an index on `name` to accelerate every expression involving `name`.
- Ignoring the write cost and storage cost.
- Optimising without measuring real query patterns.

## Lab

Generate at least 100,000 snapshots. Compare a full scan, an indexed equality lookup, and a composite-index query with a date range and ordering. Capture the query plan and timings. Explain why the database chose its plan. Then drop one index and show which query regresses.

**Checkpoint:** explain B-tree vs hash at a high level, composite index left-most ordering, and why you must inspect the query plan.

## Assigned lecture and learning resources

- [SQLite — Query Planning](https://www.sqlite.org/queryplanner.html) — How indexes support searches and multi-column queries.
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — Inspect SCAN, SEARCH and index usage.
- [PostgreSQL — Index Types](https://www.postgresql.org/docs/current/indexes-types.html) — B-tree, hash and other index families.
- [SQLite — CREATE INDEX](https://www.sqlite.org/lang_createindex.html) — Index syntax and uniqueness.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical lab — prove whether an index helps

Use SQLite and the snapshot table. Create enough rows (at least 50,000) that query-plan differences are observable.

1. Run a filter on `repository_id` and inspect it with `EXPLAIN QUERY PLAN`.
2. Add an index that matches the filter/order pattern you actually use.
3. Run the exact same query again and inspect the plan. Identify `SCAN`, `SEARCH` and the index name where SQLite reports them.
4. Compare a single-column index with a composite index for a query filtering by `repository_id` and ordering by `captured_at`.
5. Try a query whose filter does not match the index's leading columns. Observe why the index may not help.
6. Measure inserts before and after adding the index. Record the write overhead as well as read benefit.
7. Keep or remove indexes based on measured workload, not intuition.

**Deliverable:** SQL setup script, before/after query plans, timing notes and a justified index decision. Do not claim that an index guarantees a faster query; explain what the query planner actually chose.
