# Week 7 Revision — Backend Systems

## Storage hierarchy and performance
- **Latency:** time for one operation.
- **Throughput:** work or data completed per unit of time.
- **Capacity/density:** how much data fits.
- **Durability:** whether committed data survives crashes and power loss under the storage system's guarantees.
- Registers/cache are small and fast; DRAM is larger but volatile; SSD/HDD are persistent but slower; remote/archival storage adds network and retrieval costs.
- A cache trades freshness and complexity for speed; it cannot be the only copy unless its durability model supports that requirement.
- Benchmark honestly: use `time.perf_counter()`, repeat trials, report median with dataset size, hardware/runtime context and query, and avoid claiming improvement from one noisy run.
- Separate build time from lookup time and test both hit and miss cases.

## Search and Big-O
- Linear search: O(n) worst case; works on unsorted data.
- Binary search: O(log n) on sorted, random-access data using the same comparison ordering; high index access helps.
- Dictionary lookup: expected O(1) average under normal hash-table assumptions, with extra memory and possible collisions.
- Balanced search tree: O(log n); an unbalanced binary search tree can degenerate to O(n).
- Database lookup has fixed overhead even with an index; measure actual access paths rather than assuming.

## Indexes and query plans
- Indexes are auxiliary structures: they accelerate suitable lookups but consume storage and add insert/update/delete maintenance work.
- B-tree indexes support equality and ordered range scans; hash indexes are primarily equality-oriented.
- Single-column indexes help matching filters/joins; composite indexes follow left-most prefix ordering.
- `(repository_id, captured_at)` differs from `(captured_at, repository_id)`.
- Inspect plans with `EXPLAIN QUERY PLAN`; look for `SCAN` and `SEARCH` and index use. Exact output can vary across SQLite versions, so never parse it as application logic.
- Do not confuse plan shape with measured runtime; compare both. On tiny tables a full scan can be cheaper.
- Add the smallest index justified by real query patterns and measured workload; report write/storage cost too.

## Data models
- Relational: tables, constraints, joins, referential integrity and multi-row transactions; strong for structured records and business invariants.
- Document: JSON-like documents; flexible field sets, but still needs access-pattern design, validation and decisions about embedding versus referencing.
- Key-value: direct key lookup, caching, counters and short-lived state.
- Wide-column, graph and time-series stores fit specialised access patterns.
- Start with one well-chosen relational store; each additional system adds operations, backups, monitoring, consistency and security overhead.
- Embedding simplifies reads but can duplicate data and create update anomalies; referencing reduces duplication but requires joins/additional reads.
- Row-oriented storage suits complete-record reads/writes; column-oriented storage suits analytical scans of a few columns across many rows.
- "NoSQL scales better" is incomplete without naming the workload and trade-offs.

## Transactions, replication and scaling
- ACID: **Atomicity** (all or nothing), **Consistency** (committed state preserves rules), **Isolation** (concurrent transactions do not expose arbitrary intermediate states), **Durability** (committed changes survive failures per guarantees).
- Put invariants in constraints and transactions; roll back after an exception.
- Repeated refreshes need uniqueness constraints or upsert/conflict handling for repository parent rows; decide and document whether duplicate snapshots are allowed.
- Replication copies data across nodes for availability/read capacity; it is not a backup because mistakes can replicate too.
- Backups are recoverable point-in-time copies/history; test restoration.
- Asynchronous replication may serve stale reads on a lagging replica. Eventual consistency means replicas converge, not immediate freshness or data loss.
- Scale-up adds resources to one machine; scale-out adds machines and brings coordination, network calls, replication lag and partial failures.
- More app servers do not automatically remove a single database write bottleneck.

## Security and safe transport
- SQL injection is a boundary failure: fixed SQL structure with bound parameters/SQLAlchemy expressions keeps user input as data.
- Validate formats, lengths, ranges and allowed sort/pagination values, but validation is not a substitute for parameterization.
- Parameters bind values, not identifiers or SQL keywords. Map sort columns/directions to a small allow-list of application-owned expressions.
- Use least-privilege database credentials, keep secrets out of source control and logs, and do not expose stack traces, SQL or internal paths in client errors.
- HTTPS/TLS protects data in transit and authenticates the server via certificate validation; it does not prevent SQL injection or broken authorization.
- Keep certificate verification enabled; do not set `verify=False` in production code.
- Threat model assets (GitHub token, saved metadata, bookmarks), trust boundaries (CLI/HTTP input, external API, database) and mitigations.

## Capstone checklist
- Schema has clear keys, uniqueness and foreign-key constraints.
- Save/refresh updates summary and appends snapshot in one transaction; upstream failure writes no fake zero-star snapshot.
- History queries have deterministic ordering and tested date boundaries.
- At least one index is justified by before/after query plans and measurements.
- All user input is validated/parameterized; sort/pagination use allow-lists.
- Tests cover success, duplicate/repeated refresh, rollback, missing repository, empty history, invalid input and upstream failures — all offline.
- Report includes hardware/runtime context, dataset size, repetitions, median timings, plans and index trade-offs.
- README documents setup, schema, commands/routes, limitations and tests.

## Common mistakes
1. Treating replication as a backup or assuming backups need no restore test.
2. Adding indexes to every column without measuring queries or write cost.
3. Ignoring composite index column order.
4. Using one timing as proof of a performance improvement.
5. Confusing plan shape with guaranteed runtime.
6. Assuming a lagging replica or eventual consistency means data loss.
7. Building SQL with f-strings or concatenating user input.
8. Interpolating user input into `ORDER BY` instead of allow-listing.
9. Writing a fake snapshot with zero stars when an upstream request fails.
10. Leaving `verify=False` or logging tokens in production.

## Glossary
- **Latency:** duration of a single operation.
- **Throughput:** work completed per unit time.
- **Durability:** ability of committed data to survive failure.
- **Big-O:** growth of cost as input size increases.
- **Composite index:** index over multiple columns in a defined order.
- **Query plan:** database's chosen execution strategy for a query.
- **Replication:** maintaining copies of data on multiple nodes.
- **Eventual consistency:** replicas converge over time rather than guaranteeing immediate freshness.
- **Scale-out:** adding machines to distribute work.
- **Parameterized query:** fixed SQL structure with separately bound values.
- **Allow-list:** explicit set of accepted values or expressions.
- **Threat model:** structured list of assets, trust boundaries and mitigations.
