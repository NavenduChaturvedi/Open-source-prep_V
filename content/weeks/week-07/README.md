# GSoC Academy — Week 7

## Backend Systems

Seven 90-minute sessions. This week measures, models, indexes and secures the RepoExplorer backend built in Week 6. DBMS fundamentals are assumed; the work is practical profiling, query-plan evidence, design decisions, failure testing and security review.

### Prerequisites
- DBMS concepts such as keys, joins, indexes, transactions and SQL/NoSQL categories.
- Week 6 RepoExplorer code or an equivalent small Flask + SQLAlchemy + SQLite service.
- Python, SQLAlchemy 2.x, SQLite and pytest skills; no live GitHub access is needed for tests.

### Project: RepoExplorer backend
Extend and harden RepoExplorer with local snapshot history:
- update a repository summary and append a timestamped snapshot in one transaction;
- retrieve the latest snapshot, list history for a date range and compare current stars with an earlier snapshot;
- benchmark lookup strategies and inspect SQLite query plans with `EXPLAIN QUERY PLAN` before and after indexing;
- justify data-model choices from actual access patterns rather than trends;
- prevent duplicate repository rows and keep failed upstream requests from writing fake snapshots;
- use parameterized queries, validate inputs, protect secrets and keep TLS verification enabled.

### Suggested workflow
1. Continue in the Week 6 RepoExplorer project directory.
2. Follow one daily lesson per 90-minute session and keep the practical deliverable as evidence.
3. Measure first, then change: record dataset size, repetitions, timings and `EXPLAIN QUERY PLAN` output.
4. Keep tests isolated, deterministic and offline by mocking the external GitHub boundary.

### Deliverables
- A small benchmark script and recorded measurements.
- A justified index decision with before/after query plans and write-cost notes.
- Transaction rollback and repeated-refresh tests.
- Security checklist, threat-model note and secure search tests.
- A capstone performance report and evidence pack covering schema, routes, tests and limitations.

### Scope discipline
Do not install several database products just to claim NoSQL experience, add indexes without query evidence, or replace automated tests with manual checks. Keep the relational store as the source of truth unless a concrete access pattern justifies another component. The daily Markdown lessons are the teaching source of truth.
