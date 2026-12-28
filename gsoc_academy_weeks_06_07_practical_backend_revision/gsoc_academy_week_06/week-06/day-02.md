# Week 6, Day 2 — Designing models, keys and relationships

**Session target:** 90 minutes  
**Goal:** Map a small application domain into tables with constraints and relationships.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## Model the domain before writing classes

RepoExplorer stores repositories and snapshots of information fetched from GitHub. A repository has one stable identity in our local catalogue. A repository can have many snapshots over time. That is a one-to-many relationship: one repository, many snapshots.

A sensible relational design might be:

- `repositories`: local id, provider, owner, name, canonical URL, created timestamp.
- `snapshots`: local id, repository foreign key, stars, forks, open issue count, fetched timestamp.

The foreign key `snapshots.repository_id` points to `repositories.id`. It prevents a snapshot from referring to a repository that does not exist (when foreign-key enforcement is enabled). A uniqueness constraint on `(provider, owner, name)` prevents duplicate catalogue entries.

```python
from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Repository(Base):
    __tablename__ = "repositories"
    __table_args__ = (UniqueConstraint("provider", "owner", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(30), default="github")
    owner: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(100))
    snapshots: Mapped[list["Snapshot"]] = relationship(back_populates="repository")

class Snapshot(Base):
    __tablename__ = "snapshots"
    id: Mapped[int] = mapped_column(primary_key=True)
    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id"))
    stars: Mapped[int] = mapped_column(Integer)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    repository: Mapped[Repository] = relationship(back_populates="snapshots")
```

The `ForeignKey` is the database-level relationship. `relationship()` is the ORM-level navigation convenience. They are related but not interchangeable. `back_populates` tells SQLAlchemy that the two Python attributes represent opposite sides of the same relationship.

## Constraints are executable rules

Use primary keys for identity, foreign keys for referential integrity, `UNIQUE` for uniqueness, `NOT NULL` for required values, and `CHECK` constraints where appropriate. Validate at the application boundary for useful messages, but do not rely on validation alone: the database is the final guard against invalid persisted state.

A common beginner mistake is storing multiple issue labels in a comma-separated string. That makes filtering, updates and constraints awkward. If labels are important queryable entities, model them as rows and use a many-to-many association table. If a value is merely an external payload you display as-is, storing a JSON snapshot may be reasonable. Choose based on how the data is queried, updated and constrained.

## Relationship loading

An ORM relationship can be loaded lazily when accessed, or eagerly as part of a query. Lazy loading can accidentally cause an N+1 problem: one query loads 100 repositories, then accessing each repository's snapshots triggers 100 more queries. You will meet this as a performance problem later. Do not prematurely add eager loading everywhere; first understand the access pattern and inspect emitted SQL.

## Exercise

Draw an ER diagram for `Repository` and `Snapshot`. Add a `Tag` entity and model the many-to-many relation. Then answer: should `stars` live on the repository row, or only in snapshots? If you need current stars and historical growth, a current cached value plus timestamped snapshots may be useful, but avoid duplicate values unless you define which copy is authoritative.

**Checkpoint:** describe the difference between a foreign key and an ORM relationship, and explain why uniqueness should be enforced in the database.

## Assigned lecture and learning resources

- [SQLAlchemy ORM Quick Start — relationships](https://docs.sqlalchemy.org/en/20/orm/quickstart.html) — Follow the User/Address mapping and relationship sections.
- [Flask-SQLAlchemy Quick Start](https://flask-sqlalchemy.palletsprojects.com/en/stable/quickstart/) — Flask extension setup, models and app context.
- [Corey Schafer — Flask database tutorial](https://www.youtube.com/watch?v=cYWiDiIUxQc) — Watch the model/database sections; translate old query syntax to SQLAlchemy 2.x.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical build — model the feature, not a textbook example

Use the RepoExplorer domain. Model `Repository` and `RepositorySnapshot`: one repository can have many snapshots. Each snapshot records `repository_id`, `captured_at`, `stars`, `forks` and `open_issues`.

1. Add a foreign key from snapshots to repositories and an ORM relationship in both directions.
2. Add a uniqueness constraint for `Repository.full_name` so fetching the same repository twice does not create duplicate parent records.
3. Insert one repository and three snapshots. Retrieve the repository and navigate to its snapshots through the relationship.
4. Query snapshots for one repository ordered newest first.
5. Try inserting a duplicate `full_name`; observe and handle the integrity failure cleanly.
6. Draw a tiny schema diagram only after the code works. Use it to explain the relationship and constraints.

**Deliverable:** working models, a small seed script, three relationship queries and a test for duplicate repository handling.

**Engineering question:** which facts belong on the current `Repository` row, and which belong in the historical `RepositorySnapshot` table? Explain using the feature's read patterns, not generic definitions.
