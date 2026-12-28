# Week 6, Day 1 — From SQL tables to Python objects

**Session target:** 90 minutes  
**Goal:** Understand SQLAlchemy as a database toolkit and ORM, not magic that makes SQL disappear.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## The problem SQLAlchemy solves

A relational database stores rows and columns. Python code naturally works with objects, dictionaries and functions. Without a mapping layer, every feature repeatedly converts between rows and Python values, assembles SQL strings, maps returned columns, and handles connection lifetimes. SQLAlchemy provides a consistent toolkit for those jobs.

There are two related layers. **SQLAlchemy Core** gives you explicit SQL construction, connections and results. **SQLAlchemy ORM** adds mapped Python classes and a unit-of-work system that tracks object changes. The ORM is built on Core; it does not replace the relational model. You still need to understand tables, keys, joins, constraints and transactions.

Think about a repository catalogue. A `Repository` row might contain `id`, `owner`, `name`, `description`, `stars` and `updated_at`. A mapped `Repository` Python object represents one row. A model class describes the table; an instance represents one record.

```python
from sqlalchemy import create_engine, String, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

class Base(DeclarativeBase):
    pass

class Repository(Base):
    __tablename__ = "repositories"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(100))
    stars: Mapped[int] = mapped_column(Integer, default=0)

engine = create_engine("sqlite:///repodb.sqlite", echo=True)
Base.metadata.create_all(engine)

with Session(engine) as session:
    repo = Repository(owner="octocat", name="Hello-World", stars=42)
    session.add(repo)
    session.commit()
```

The `Engine` is the long-lived connection factory and pool manager. A `Session` is a unit of work through which objects are queried and changes are coordinated. `add()` stages an object; `commit()` flushes pending SQL and commits the transaction. The primary key is normally populated after insertion. `echo=True` is useful while learning because it reveals the SQL generated behind the Python calls. Turn it off for normal operation.

## What the ORM does not do

It does not make bad data models good. It does not mean every query is efficient. It does not remove transaction boundaries. It does not guarantee that a schema change is applied to an existing database. And it does not make untrusted input safe if you bypass parameter binding and build SQL strings yourself.

## A useful mental trace

When code adds a `Repository`, SQLAlchemy tracks the object in the session. At flush/commit, it emits an `INSERT`. The database enforces constraints and stores the row. The ORM then synchronizes generated values, such as an integer primary key, back onto the Python object. On a later query, SQL is emitted and rows are materialized as mapped objects.

## Guided investigation

1. Run the example with `echo=True`. Read the `CREATE TABLE` and `INSERT` statements.
2. Remove `session.commit()` and close the session. Reopen a new session and check whether the row exists. Explain why it does not.
3. Change `stars` to `String` in the model, but do not recreate the database. Observe why `create_all()` is not a schema migration.
4. Replace the ORM insert with a Core `insert()` statement after reading the Unified Tutorial. Compare what each layer gives you.

**Checkpoint:** explain Engine, Session, mapped class, instance, table, row, flush and commit without saying “SQLAlchemy just saves it.”

## Assigned lecture and learning resources

- [Corey Schafer — Flask database with Flask-SQLAlchemy](https://www.youtube.com/watch?v=cYWiDiIUxQc) — A practical ORM walkthrough. It is older and uses earlier SQLAlchemy patterns in places; use it for the mental model, then follow current SQLAlchemy 2.x docs for syntax.
- [SQLAlchemy 2.0 ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html) — Current model, engine, session, insert and select examples.
- [SQLAlchemy Unified Tutorial](https://docs.sqlalchemy.org/en/20/tutorial/) — The deeper reference for Core and ORM.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical build — map an existing schema into Python

**Do not spend this session relearning what a table, row, primary key or SELECT statement is.** Treat those as known. The engineering question is how to make a Python application work with an existing relational database without scattering SQL throughout the codebase.

1. Create a fresh `repoexplorer` project and a virtual environment. Install `sqlalchemy`.
2. Create `database.py` with an SQLite engine and a `Session` factory. Keep connection setup out of your route handlers.
3. Define a `Repository` model with `id`, `owner`, `name`, `full_name`, `stars`, `forks`, `open_issues`, `default_branch`, `html_url` and `updated_at`.
4. Create the table, insert two sample repositories, query them back, and print the values.
5. Turn on SQL statement logging temporarily. Compare the Python operation with the SQL that SQLAlchemy emits.
6. Write one test that proves a repository can be inserted and retrieved.

**Deliverable:** a runnable project, one model, one database setup module, one test, and a short note mapping each Python attribute to its database column. The point is not to memorise ORM vocabulary; it is to understand the code path from Python object to SQL statement to stored row.

**Debugging challenge:** deliberately misspell a mapped column, then diagnose the error from the traceback. Restore it and explain why the ORM cannot infer your intended field name.
