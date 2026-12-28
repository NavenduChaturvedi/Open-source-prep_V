# Week 6, Day 3 — Sessions, CRUD and transaction boundaries

**Session target:** 90 minutes  
**Goal:** Perform queries and writes safely, and understand when changes become durable.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## A Session is a unit of work

The SQLAlchemy `Session` tracks objects you load and modify, coordinates SQL statements, and manages a transaction. It is not simply a global database variable. Give a unit of work a clear lifetime, use context managers, and understand what happens on success and failure. Flask-SQLAlchemy scopes a session to the active application/request context and cleans it up after the request; plain SQLAlchemy code typically uses `with Session(engine) as session:`.

SQLAlchemy 2.x encourages `select()` statements executed through a Session:

```python
from sqlalchemy import select

with Session(engine) as session:
    stmt = select(Repository).where(Repository.owner == "octocat")
    repositories = session.scalars(stmt).all()
```

`select()` constructs a statement. `session.scalars()` executes it and yields the first selected column as Python values. `.all()` materializes the results. Filtering, ordering, limits and joins should be explicit and readable.

## CRUD with a transaction

- **Create:** instantiate a mapped object, add it to the session, commit.
- **Read:** build a `select()` and execute it.
- **Update:** load the row, change attributes, commit.
- **Delete:** load the row, call `session.delete()`, commit.

A transaction groups changes into one logical operation. Imagine saving a repository and its first snapshot. If the repository insert succeeds but the snapshot insert fails, you may not want a half-finished state. Put both changes in one transaction. On failure, roll back.

```python
with Session(engine) as session:
    try:
        repo = Repository(owner="octocat", name="Hello-World")
        session.add(repo)
        session.flush()  # obtains repo.id without committing yet
        session.add(Snapshot(repository_id=repo.id, stars=42, fetched_at=now))
        session.commit()
    except Exception:
        session.rollback()
        raise
```

`flush()` sends pending SQL inside the current transaction. It does not commit. That distinction matters. A commit makes the transaction durable according to the database's guarantees; rollback abandons the uncommitted work. Never catch an exception, print “failed”, and continue using a session whose transaction is in a failed state without rolling it back.

## Query correctness

Use `.one_or_none()` when zero or one result is expected; it raises if multiple rows violate that assumption. Use `.first()` when you genuinely want the first row and have an explicit ordering if “first” has meaning. Avoid fetching every row and filtering in Python when the database can filter. Avoid returning ORM objects after their session is closed unless you understand expiration and detached-object behaviour; serialize the fields you need while the session is active.

## Guided debugging

1. Add two repositories with the same `(provider, owner, name)`. Confirm the unique constraint rejects the second.
2. Insert a repository and a snapshot, then force the snapshot insert to fail. Confirm rollback leaves neither write committed.
3. Modify a repository but forget to commit. Open a separate session and inspect the value.
4. Query by owner and inspect the SQL with `echo=True`.

**Checkpoint:** explain the difference between add, flush, commit and rollback. Draw the transaction boundary around a multi-table operation.

## Assigned lecture and learning resources

- [SQLAlchemy Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) — Identity map, transaction lifetime, commit and rollback.
- [SQLAlchemy ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html) — Add, select, join, update and delete patterns.
- [Corey Schafer — Flask database tutorial](https://www.youtube.com/watch?v=cYWiDiIUxQc) — Focus on creating, querying and committing records.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical build — make a fetch operation atomic

Implement `save_repository_snapshot(payload)`. It should create the repository if it does not exist, update its current statistics, and append a timestamped snapshot. Those changes represent one logical operation.

1. Start a session and locate the repository by `full_name`.
2. Insert or update the parent row.
3. Add the snapshot row.
4. Commit only after both changes are ready.
5. Force a failure between the parent update and snapshot insert. Confirm that rollback prevents a half-written result.
6. Add tests for successful save, rollback, missing fields and duplicate fetches.
7. Ensure the session is closed or scoped correctly even when an exception occurs.

**Deliverable:** tested persistence service with a clear transaction boundary. Include one test proving that a failed snapshot write does not leave a partially updated repository.

**Debugging challenge:** remove the commit temporarily. Restart the program and inspect the database. Explain why an in-memory object looking updated is not proof that the change was committed.
