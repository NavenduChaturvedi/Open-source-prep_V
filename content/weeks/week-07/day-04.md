# Day 4 — Python and SQLite: A Clean Database Layer

**Target time:** 90 minutes

## Learning goals
- Connect Python to SQLite with the standard library.
- Separate connection/schema setup from application logic.
- Use parameterised SQL rather than string interpolation.
- Handle rows and database exceptions predictably.

## Lecture (20 min)
### 1. The standard-library driver
Python includes `sqlite3`; no ORM or external database server is required:
```python
import sqlite3
from pathlib import Path

DB_PATH = Path("data/reposhelf.sqlite3")

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection
```
Use a stable path. Avoid creating a fresh database in whichever working directory the user happened to launch the command from.

### 2. Parameterise values
Unsafe:
```python
sql = f"SELECT * FROM repositories WHERE language = '{language}'"
```
Safe:
```python
row = connection.execute(
    "SELECT * FROM repositories WHERE language = ?",
    (language,),
).fetchone()
```
Never use f-strings or concatenation to insert user-provided values into SQL. Parameters protect values, not SQL identifiers such as table names; keep identifiers fixed or validate them against an allow-list.

### 3. Keep responsibilities clear
A sensible small structure:
```text
reposhelf/
  __init__.py
  db.py          # connection and schema initialisation
  repository.py  # data access functions
  importer.py    # input validation and import
  cli.py         # argparse commands
schema.sql
tests/
```
Avoid a giant file where parsing, SQL, command-line output and business rules are tangled together.

### 4. Return useful data
Use `sqlite3.Row` or convert results into ordinary dictionaries at a clear boundary. Do not let raw connection objects leak throughout the whole program.

## Guided work (40 min)
Implement:
- `connect(db_path)`
- `initialise_database(connection)`
- `get_repository(connection, full_name)`
- `list_repositories(connection, language=None, min_stars=0, limit=20)`

All user-controlled values must be bound parameters. Validate limits and star thresholds before querying.

## Independent exercise (20 min)
Write one additional query function for language statistics. Keep SQL readable and return predictable data structures.

## Exit check (10 min)
Explain why parameter placeholders are not a way to parameterise a table name. What does `row_factory` change? Why should the DB path be deliberate?

## Evidence
Commit the database module and a short example script that initialises a temporary database and runs a query.

## References
- Python sqlite3 documentation: https://docs.python.org/3/library/sqlite3.html
- Python DB-API overview: https://peps.python.org/pep-0249/
