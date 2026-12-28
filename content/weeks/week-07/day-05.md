# Week 7, Day 5 — Transactions, consistency, replication and scaling

**Session target:** 90 minutes  
**Goal:** Understand all-or-nothing operations and the trade-offs involved in distributing data.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## ACID in practical terms

A transaction groups several database operations into one logical unit. ACID describes four important properties: **Atomicity** — all the operations happen or none do; **Consistency** — a committed transaction preserves defined database rules; **Isolation** — concurrent transactions do not expose arbitrary intermediate states; **Durability** — committed changes survive failures according to the database's guarantees.

Consider a transfer of ₹500 from account A to account B. If the debit succeeds but the credit fails, the system must not leave money missing. Both updates belong in one transaction. A database transaction does not automatically know the business rule “money must not disappear”; your constraints and transaction logic must encode the invariant.

## Isolation and concurrency

When multiple clients read and write at the same time, the database must control what each transaction can observe. Isolation levels describe guarantees and trade-offs. Depending on the database and level, phenomena such as dirty reads, non-repeatable reads and phantom reads may be possible or prevented. You do not need to memorise every vendor's implementation today; understand that concurrent execution can change what a query sees and that database engines expose isolation controls.

## Replication and backups solve different problems

Replication keeps copies of data on multiple nodes, often to improve availability or read capacity. It does not replace backups. A mistaken deletion can replicate to every replica. A backup is a recoverable point-in-time copy or history, depending on the strategy. Test restoration; an untested backup is an optimistic file.

Replication can be synchronous or asynchronous. With asynchronous replication, a write may be acknowledged before every replica has received it. A read from a lagging replica may therefore return older data. Eventual consistency means replicas are expected to converge if updates stop and communication proceeds; it does not mean every read is immediately current.

## Scaling up and scaling out

Scale-up means adding resources to one machine: CPU, RAM or faster storage. Scale-out means adding machines and distributing work. Scale-out can increase capacity but introduces network calls, coordination, replication lag, partial failures and operational complexity. A database cluster is not automatically faster for every query. First profile the application, optimise query patterns and understand the workload.

## ACID and BASE

BASE is a broad description often used for distributed systems that favour availability and eventual convergence: basically available, soft state and eventual consistency. It is not a formal replacement standard that every NoSQL database follows. Real systems make nuanced choices; some NoSQL databases support strong transactions, and relational databases can be distributed. Avoid simplistic “SQL = ACID, NoSQL = BASE” claims.

## Exercise

Design the save operation for a repository and its snapshot. State the invariant, transaction boundary, rollback behaviour and how duplicate fetches are handled. Then imagine the database is replicated asynchronously: what could a user see if they immediately read from a lagging replica?

**Checkpoint:** distinguish transaction atomicity, replication and backup. Explain why eventual consistency is not the same as data loss.

## Assigned lecture and learning resources

- [PostgreSQL — Transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html) — All-or-nothing multi-step operations.
- [SQLite — Atomic Commit](https://www.sqlite.org/atomiccommit.html) — Durability and crash-safe commit concepts.
- [MongoDB — Data Modeling](https://www.mongodb.com/docs/manual/data-modeling/) — Access patterns and flexible document structures.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical lab — test transaction behaviour and failure recovery

Use the snapshot refresh operation from Week 6.

1. Write a transaction that updates the repository summary and inserts its snapshot together.
2. Inject a failure after the update but before the snapshot insert. Verify rollback leaves the database consistent.
3. Simulate two refreshes arriving close together. Identify what can race and what uniqueness constraints or transaction boundaries protect.
4. Make the refresh operation safe to repeat: fetching the same upstream state should not create duplicate repository rows. Decide whether duplicate snapshots are acceptable and document the rule.
5. Add a test for rollback and a test for repeated refresh.
6. Draw a simple deployment sketch showing one application instance and one database. Then show what changes if two app instances share the same database.
7. Explain why adding more app servers does not automatically make a single database write bottleneck disappear.

**Deliverable:** transaction tests, idempotency rule and a short scaling diagram. Keep distributed consistency theory tied to a concrete failure mode in this application.
