# Day 1 — From Requirements to a Relational Schema

**Target time:** 90 minutes

## Learning goals
- Translate application requirements into entities, attributes and relationships.
- Choose primary keys, candidate keys and foreign keys deliberately.
- Use constraints to protect invariants at the database boundary.
- Recognise when a single table is enough and when relationships deserve separate tables.

## Lecture (20 min)
You already know relational theory. Today the challenge is applying it without overdesigning.

### 1. Start from questions the app must answer
RepoShelf should answer questions such as:
- Which repositories have at least 500 stars?
- Which Python repositories were updated recently?
- Which language has the highest average star count?
- Which repositories share a topic?

The questions suggest the data and access patterns. They do not automatically justify a table for every noun.

### 2. Keys and constraints
A primary key identifies a row. A natural key such as `full_name` can also be unique, but a stable internal integer key is convenient for references. Add `NOT NULL`, `UNIQUE`, `CHECK` and foreign-key constraints where they represent real invariants.

Examples:
```sql
CREATE TABLE repositories (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL UNIQUE,
    description TEXT,
    language TEXT,
    stars INTEGER NOT NULL DEFAULT 0 CHECK (stars >= 0),
    forks INTEGER NOT NULL DEFAULT 0 CHECK (forks >= 0),
    open_issues INTEGER NOT NULL DEFAULT 0 CHECK (open_issues >= 0),
    html_url TEXT NOT NULL,
    updated_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 3. Model many-to-many relationships only when needed
A repository can have many topics and a topic can belong to many repositories. That is many-to-many:
```sql
CREATE TABLE topics (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE repository_topics (
    repository_id INTEGER NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    PRIMARY KEY (repository_id, topic_id)
);
```
A junction table represents the relationship. The composite primary key prevents duplicate associations.

### 4. Normalisation as a practical tool
Avoid storing comma-separated topic names in one field if you need to filter, join or count topics. But do not normalise imaginary future requirements. Start with the smallest schema that supports today's use cases.

## Guided work (40 min)
1. Write down five RepoShelf questions the app must answer.
2. Draft the `repositories` table.
3. Identify at least four constraints and explain the invariant each protects.
4. Decide whether topics need separate tables in v1. Justify your decision.
5. Draw a small ER diagram (paper is fine).

## Independent exercise (20 min)
Create `schema.sql`. Enable foreign keys in each SQLite connection with `PRAGMA foreign_keys = ON`. Add a second table only if your design requires it.

## Exit check (10 min)
Answer in your own words:
1. Why might `full_name` be unique even when the table has an integer primary key?
2. What bad data does `CHECK (stars >= 0)` prevent?
3. Why is a many-to-many relationship represented by a junction table?

## Evidence
Commit `schema.sql` and a short `design-decisions.md` explaining the keys, constraints and any deliberate omissions.

## References
- SQLite CREATE TABLE: https://www.sqlite.org/lang_createtable.html
- SQLite foreign keys: https://www.sqlite.org/foreignkeys.html
