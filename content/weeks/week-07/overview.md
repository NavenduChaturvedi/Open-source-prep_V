# Week 7 — Backend Systems

**Duration:** 7 sessions × 90 minutes  
**Project:** RepoExplorer — measure, model, index and protect the backend

## Mission
Treat the RepoExplorer backend from Week 6 as a real system to measure and harden. You will benchmark storage and lookup costs, inspect SQLite query plans, justify indexes and data-model choices from access patterns, test transaction failure and idempotency, secure the application's data boundaries, and deliver a capstone evidence pack.

## Prerequisites
- DBMS concepts: keys, joins, indexes, transactions, ACID vocabulary, and SQL/NoSQL categories.
- Week 6 RepoExplorer models, GitHub client, Flask routes and transaction service (or equivalent code you can adapt).
- Python, SQLAlchemy 2.x, SQLite and pytest fundamentals.

## Learning outcomes
By the end of this week, you can:
1. Relate storage layers to latency, throughput, capacity and durability, and measure an application's actual access path.
2. Use Big-O reasoning to explain lookup-strategy costs and benchmark list, dictionary and database lookups honestly.
3. Create and evaluate indexes with `EXPLAIN QUERY PLAN`, composite key ordering and measured read/write trade-offs.
4. Choose relational, document or key-value approaches from concrete access patterns and consistency needs.
5. Test transaction failure, repeated refreshes, replication/backup assumptions and scaling constraints.
6. Prevent SQL injection with parameterized access and allow-listed identifiers, protect secrets and keep TLS verification enabled.
7. Deliver a tested, documented RepoExplorer capstone with query-plan and performance evidence.

## Project: RepoExplorer snapshot history
Extend RepoExplorer so each successful fetch updates the repository summary and appends a timestamped snapshot. The service must support:
- retrieving the latest snapshot;
- listing snapshot history for a date range;
- comparing current stars with an earlier snapshot;
- preserving atomic saves and safe behaviour when GitHub fails;
- demonstrating index/query-plan evidence and security controls.

## Weekly evidence pack
- Benchmark script and measured results table.
- Before/after `EXPLAIN QUERY PLAN` output and a justified index decision.
- Transaction rollback and repeated-refresh tests.
- Secure search route, input-validation tests and threat-model note.
- Capstone test output, sample API requests, schema diagram, architecture decision and performance report.

The daily lessons are the teaching source of truth. DBMS theory is treated as prior knowledge; use the Week 7 resource map for implementation references and experiments.
