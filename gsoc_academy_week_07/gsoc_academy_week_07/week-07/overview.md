# Week 7 — Databases, SQL and Python Integration

**Duration:** 7 sessions × 90 minutes  
**Project:** RepoShelf — a repository research catalogue

## Why this week matters
A database is not just a place to dump dictionaries. Good application code models entities and relationships, protects data with constraints, uses transactions for coherent changes, and asks the database to do the work it is designed to do. This week connects your DBMS knowledge to real Python application code.

## Outcomes
By the end of the week, you should be able to:
1. Design a small relational schema from application requirements.
2. Write joins, aggregation, subqueries and useful filters.
3. Explain when constraints, indexes and transactions matter.
4. Connect Python to SQLite using the standard library.
5. Write safe parameterised queries and handle database errors.
6. Import JSON/CSV records idempotently and export query results.
7. Test database behaviour and explain your design trade-offs.

## RepoShelf data model
Start with one `repositories` table. Add a `topics` table and a junction table only if you can justify the relationship and implement it cleanly.

Suggested core columns:
- `id`: integer primary key
- `full_name`: unique, non-null repository identifier
- `description`: nullable text
- `language`: nullable text
- `stars`: non-negative integer
- `forks`: non-negative integer
- `open_issues`: non-negative integer
- `html_url`: non-null URL text
- `updated_at`: nullable timestamp text
- `created_at`: timestamp text

Do not blindly copy every field returned by an API. Store fields that serve a clear product or query need.

## Session rhythm
- 15–20 min: lecture and worked examples
- 40–45 min: guided implementation and exercises
- 15–20 min: independent task
- 5–10 min: exit check and evidence

## Deliverables
- `schema.sql`
- Python database module
- import command with validation and transaction handling
- at least five useful SQL queries
- CSV export
- automated tests
- README with setup, commands, schema and design decisions

## Quality bar
A successful project is repeatable, safe against SQL injection, handles malformed input without corrupting existing data, and can explain why each table, constraint and index exists.
