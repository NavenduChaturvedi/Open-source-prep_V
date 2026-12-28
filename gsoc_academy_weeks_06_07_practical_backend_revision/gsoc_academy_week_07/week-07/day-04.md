# Week 7, Day 4 — Relational and NoSQL data models

**Session target:** 90 minutes  
**Goal:** Compare data models by access pattern and consistency needs, not by hype.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## SQL versus NoSQL is not a popularity contest

Relational databases organise data into tables with defined relationships and constraints. They are strong when the application needs structured records, joins, referential integrity and multi-row transactions. NoSQL is a broad family of models rather than one database design. It includes document, key-value, wide-column and graph systems. Different models solve different access and scaling problems.

A document database stores records as documents, commonly JSON-like structures. Fields may vary between documents, though schema validation can still be applied. A key-value store maps keys to values and is useful for direct lookup, caching, counters and short-lived state. Column-family/wide-column stores organise data around partition and clustering keys for large distributed workloads. Graph databases represent entities as nodes and relationships as edges, making relationship traversal central to the model. Time-series databases organise timestamped measurements for efficient ingestion and analysis.

## Model from access patterns

Suppose RepoExplorer stores repository metadata, time-stamped snapshots, user bookmarks and activity events. A relational model is a natural fit for repository identity, users, bookmarks and foreign-key relationships. A document store could be useful if you need to archive heterogeneous external API payloads that evolve over time. A key-value cache could hold a short-lived response keyed by repository identity. A time-series database might make sense if the product grows into high-volume metrics analysis. A graph database could be useful for exploring dependency or contributor relationships.

That does not mean you should use five databases. Each additional system brings operational complexity, backups, monitoring, security, deployment and data consistency problems. A single well-chosen relational database is often the best starting point.

## Denormalisation and embedding

Relational design often separates entities to reduce duplication and enforce relationships. Document design often embeds data that is read together, or references related documents when data is large, shared or frequently updated independently. Neither strategy is universally superior. Embedding can make reads simpler but creates duplication and update anomalies. Referencing can reduce duplication but requires additional reads or joins performed by application logic.

## Row versus column orientation

Row-oriented storage is convenient when an application reads or updates complete records. Column-oriented storage can be efficient for analytical queries that scan a few columns across many rows. The physical layout influences compression, IO and query patterns. Do not confuse a column-oriented analytical store with a relational schema's logical columns.

## Decision exercise

Choose a primary data model for each workload and justify it: (1) banking transfers with strict multi-record consistency; (2) user session cache with short TTL; (3) flexible product catalogue; (4) social graph recommendations; (5) billions of timestamped sensor readings. There can be multiple reasonable answers, but you must name the access pattern and trade-off.

**Checkpoint:** explain why “NoSQL scales better” is an incomplete statement and why schema flexibility does not mean no data modelling.

## Assigned lecture and learning resources

- [MongoDB — Data Modeling](https://www.mongodb.com/docs/manual/data-modeling/) — Document modelling and access-pattern thinking.
- [Redis — Keys and Values](https://redis.io/docs/latest/develop/use/keyspace/) — Key-value data and Redis data types.
- [PostgreSQL — Transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html) — Relational transaction semantics for comparison.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical lab — make a data-model decision

Do not install three database products just to say you have tried NoSQL. Use RepoExplorer's real access patterns and compare models on paper and with small executable examples.

1. List the application's read/write patterns: current repository summary, historical snapshots, lookup by full name, list history by time range.
2. Keep the canonical implementation relational in SQLite. Identify which constraints and relationships it enforces.
3. Create a JSON document representing one repository plus a bounded set of recent snapshots. Write a Python function that reads the same fields from that document.
4. Model a cache entry as a key-value pair (`repo:<owner>/<name>` → serialized summary) and define invalidation rules.
5. Compare the models for update complexity, duplication, query flexibility, consistency and operational burden.
6. Write a one-page decision record explaining why the relational store remains the source of truth and where a document or key-value store might help later.

**Deliverable:** access-pattern table, JSON example, cache-key design and a reasoned architecture decision. No database fanboyism: choose based on workload.
