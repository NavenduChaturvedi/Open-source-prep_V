# Week 7, Day 7 — Backend Systems capstone — measure, model, protect

**Session target:** 90 minutes  
**Goal:** Bring the week together by designing a data-backed feature and proving its behaviour with evidence.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## The brief

Extend RepoExplorer so it stores a local history of repository snapshots. Each fetch should update the repository's current summary and append a timestamped snapshot. The system must support: retrieving the latest snapshot, listing history for a date range, and comparing current stars with an earlier snapshot.

## Design before code

Draw the entity relationship diagram. Define primary and foreign keys, uniqueness constraints and indexes from the query patterns. State the transaction boundary for saving a fetch. Decide how to represent a failed upstream fetch: do not create a fake snapshot with zero stars. Distinguish “the repository has zero stars” from “the API request failed.”

## Implementation tasks

1. Create repository and snapshot models. Add uniqueness and foreign-key constraints.
2. Implement a service that writes the repository update and snapshot in one transaction. Roll back on failure.
3. Implement history queries with a date range and deterministic ordering.
4. Add a composite index only if your query plan and measurements justify it.
5. Inspect the plan with `EXPLAIN QUERY PLAN`. Capture before/after evidence.
6. Ensure all user-supplied values are parameterized. Validate sort and pagination options with allow-lists.
7. Write tests for successful save, duplicate fetch, failed transaction, missing repository, empty history and date boundaries.

## Performance report

Create a reproducible dataset large enough to make the query plan meaningful. Record hardware/runtime context, dataset size, query, number of repetitions, median time and query plan. Do not report only the fastest run. Explain the trade-off: index size and write cost versus read improvement.

## Design review questions

- What is the source of truth for current repository metadata?
- Can a failed network call corrupt historical data?
- What happens if two fetches for the same repository happen close together?
- Which database constraints protect against duplicate records?
- Which query uses each index?
- What happens if the process crashes before commit?
- Are backups separate from replicas?
- What sensitive information must never enter logs?

## Definition of done

The capstone is complete when a clean checkout can create its database, fetch public repository data, save snapshots, retrieve history, pass automated tests without internet access, and produce a short performance report with query-plan evidence. The README explains setup, schema, routes/commands, limitations and how to run tests.

**Final checkpoint:** give a five-minute engineering walkthrough. Explain the data model, one transaction, one query plan, one security control and one measured performance trade-off. If the explanation depends on “the ORM handles it,” go one level deeper.

## Assigned lecture and learning resources

- [SQLite — Query Planning](https://www.sqlite.org/queryplanner.html) — Measure and explain index effects.
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — Inspect the actual chosen plan.
- [OWASP — SQL Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) — Review database access boundaries.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Capstone — ship a measured backend feature

Finish RepoExplorer as a small but credible backend service.

**Required feature:** save repository snapshots, retrieve the latest summary, list history for a date range and compare current stars with an earlier snapshot.

**Engineering requirements:**
- A clear relational schema with constraints and a tested transaction boundary.
- A GitHub client with timeouts, bounded error handling and rate-limit awareness.
- Flask routes with stable JSON contracts and correct status codes.
- At least one measured query-plan/index improvement, supported by before/after evidence.
- Input validation and parameterized database access.
- Automated tests for normal, missing, invalid and upstream-failure cases.
- A README with setup, configuration, migration/schema notes, run instructions and API examples.

**Final evidence pack:** test output, sample `curl` requests, benchmark table, before/after query plans, schema diagram and a short architecture decision record. If a result is slower after adding an index, report it. Honest measurements beat pretty fiction.
