# Week 7, Day 1 — Where application data actually lives

**Session target:** 90 minutes  
**Goal:** Relate storage hierarchy to latency, throughput, capacity, cost and durability.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## Memory is a hierarchy, not one bucket

A running application uses several storage layers. CPU registers and caches are extremely fast but small and close to the processor. Main memory (DRAM) is larger but slower and volatile: its contents disappear when power is removed. SSDs and HDDs provide persistent storage with much larger capacity but higher access latency. Remote object storage and archival systems can be even farther away and slower to retrieve.

The exact latency and throughput depend on hardware, workload, queueing and software. Avoid memorising one magic number as if every SSD or network behaves identically. The useful model is comparative: registers/cache are tiny and fast; RAM is larger and volatile; local persistent storage is durable but slower; remote and archival storage add network and retrieval costs.

## Four different performance questions

- **Latency:** how long does one operation take?
- **Throughput:** how much work or data can be completed per unit of time?
- **Capacity/density:** how much data fits?
- **Durability:** does committed data survive process crashes, OS crashes or power loss under the storage system's stated guarantees?

A system can have high throughput but poor latency for one request. A database can serve many reads per second while an individual query is slow. A cache can reduce average latency but cannot be the only copy of important data unless its durability model supports that requirement.

## Why backend engineers care

Suppose RepoExplorer fetches repository metadata from GitHub every time a user opens a page. The request pays network latency each time and may hit rate limits. Storing a local snapshot reduces repeated network calls, but now you must decide how stale the snapshot may be and how refreshes work. Caching trades freshness and complexity for speed. Persisting snapshots costs disk space but lets you analyse growth over time.

A performance budget should identify where time is spent: client network, server processing, database query, disk access, or serialization. “The database is slow” is not a diagnosis. Measure the operation and isolate the bottleneck.

## Practical experiment

1. Create a table with 100,000 synthetic repository snapshots.
2. Measure a query that filters by `repository_id` before adding an index.
3. Add an index and measure again.
4. Repeat with a query returning many rows. Notice that an index does not make every query free; reading many records still costs work.
5. Record query time, rows returned, database size and the query plan.

Use `time.perf_counter()` for elapsed time and run multiple trials. Keep the dataset and query identical between comparisons. Do not claim an improvement based on one noisy measurement.

## Durability is not “it wrote to a variable”

An in-memory object is not persistent. A successful database commit is intended to provide durability according to the database engine and configuration. SQLite's atomic commit documentation explains how a transaction appears all-or-nothing even when physical storage writes happen in stages. This is why transaction and storage guarantees matter to application correctness, not just speed.

**Checkpoint:** explain why cache, RAM, SSD and remote storage are not interchangeable, and distinguish latency from throughput.

## Assigned lecture and learning resources

- [Computer Memory Hierarchy — overview](https://www.geeksforgeeks.org/computer-organization-architecture/memory-hierarchy-design-and-its-characteristics/) — A visual recap of registers, cache, RAM and secondary storage; use as a secondary explainer.
- [SQLite — Atomic Commit](https://www.sqlite.org/atomiccommit.html) — A deeper look at durable writes and why storage guarantees matter.
- [Corey Schafer — Python playlist](https://youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) — Supplementary Python context; not a substitute for the storage concepts.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical lab — measure the data path

Treat the storage hierarchy as a performance model, not a memorisation exercise. Use RepoExplorer's snapshot history to identify where time is actually spent.

1. Generate a local dataset of at least 20,000 repository snapshots with deterministic random data.
2. Measure a lookup against an in-memory Python list, then against a dictionary keyed by `full_name`.
3. Measure a query against the SQLite database file. Use `time.perf_counter()` and repeat each measurement enough times to avoid drawing conclusions from one run.
4. Compare cold-ish and repeated reads, but label the results honestly: the operating system may cache file data, so this is not a laboratory-grade disk benchmark.
5. Record dataset size, machine, query, repetitions and median time.
6. Explain which layer is likely involved in each operation: Python memory, database page cache, filesystem and persistent storage.

**Deliverable:** a small benchmark script and a table of measured results. No one gets points for repeating that RAM is faster than disk; the goal is to measure and explain an application's actual access path.
