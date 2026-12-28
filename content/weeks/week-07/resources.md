# Week 7 — Resource map

**Theme:** Backend data systems, performance, storage and security.

**Prerequisite assumption:** DBMS concepts such as keys, joins, indexes, transactions and SQL/NoSQL categories have already been studied. These links support practical experiments and design decisions; do not assign them as theory chapters to memorise.

## Day 1: Where application data actually lives
- [Computer Memory Hierarchy — overview](https://www.geeksforgeeks.org/computer-organization-architecture/memory-hierarchy-design-and-its-characteristics/) — A visual recap of registers, cache, RAM and secondary storage; use as a secondary explainer.
- [SQLite — Atomic Commit](https://www.sqlite.org/atomiccommit.html) — A deeper look at durable writes and why storage guarantees matter.
- [Corey Schafer — Python playlist](https://youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) — Supplementary Python context; not a substitute for the storage concepts.

## Day 2: Searching, Big-O and the cost of finding things
- [Big-O notation — VisuAlgo](https://visualgo.net/en/sorting) — Interactive algorithm visualisation for comparing growth and operations.
- [OpenDSA — Searching](https://opendsa.cs.vt.edu/OpenDSA/Books/nyu/csci-ua102/spring-2021/section_5/html/SearchIntro.html) — Linear and binary search explanations and visualisations.
- [OpenDSA — Binary Search Trees](https://opendsa.cs.vt.edu/OpenDSA/Books/Catalog/html/BST.html) — Tree search and shape-dependent performance.

## Day 3: Indexes and query plans — make the database show its work
- [SQLite — Query Planning](https://www.sqlite.org/queryplanner.html) — How indexes support searches and multi-column queries.
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — Inspect SCAN, SEARCH and index usage.
- [PostgreSQL — Index Types](https://www.postgresql.org/docs/current/indexes-types.html) — B-tree, hash and other index families.
- [SQLite — CREATE INDEX](https://www.sqlite.org/lang_createindex.html) — Index syntax and uniqueness.

## Day 4: Relational and NoSQL data models
- [MongoDB — Data Modeling](https://www.mongodb.com/docs/manual/data-modeling/) — Document modelling and access-pattern thinking.
- [Redis — Keys and Values](https://redis.io/docs/latest/develop/use/keyspace/) — Key-value data and Redis data types.
- [PostgreSQL — Transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html) — Relational transaction semantics for comparison.

## Day 5: Transactions, consistency, replication and scaling
- [PostgreSQL — Transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html) — All-or-nothing multi-step operations.
- [SQLite — Atomic Commit](https://www.sqlite.org/atomiccommit.html) — Durability and crash-safe commit concepts.
- [MongoDB — Data Modeling](https://www.mongodb.com/docs/manual/data-modeling/) — Access patterns and flexible document structures.

## Day 6: Database security and safe transport
- [OWASP — SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) — Parameterized queries and safe query construction.
- [MDN — HTTPS](https://developer.mozilla.org/en-US/docs/Glossary/HTTPS) — TLS-protected HTTP overview.
- [OWASP — Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html) — Practical TLS configuration principles.

## Day 7: Backend Systems capstone — measure, model, protect
- [SQLite — Query Planning](https://www.sqlite.org/queryplanner.html) — Measure and explain index effects.
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html) — Inspect the actual chosen plan.
- [OWASP — SQL Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) — Review database access boundaries.
