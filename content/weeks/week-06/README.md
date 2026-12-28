# GSoC Academy — Week 6

## SQLAlchemy and REST APIs

Seven 90-minute sessions. This week applies the relational database knowledge from DBMS to a practical Python backend: SQLAlchemy 2.x models and sessions, Flask integration, REST contracts, and a resilient GitHub API client for RepoExplorer.

### Prerequisites
- DBMS fundamentals: tables, keys, joins, constraints, indexes and transactions.
- Week 4 Python skills and Week 5 project structure, virtual environments, logging and pytest.
- A GitHub account is optional for public repository requests; never commit tokens or credentials.

### Project: RepoExplorer
Build a database-backed Flask service that stores repositories and timestamped snapshots:

- model repositories and snapshots with SQLAlchemy 2.x conventions;
- use explicit session and transaction boundaries for multi-table saves;
- expose repository listing, detail and refresh endpoints with stable JSON responses;
- isolate GitHub HTTP calls in a client module with timeouts, rate-limit awareness and clear error handling;
- document the API with OpenAPI and test it offline by mocking the external HTTP boundary.

### Dependencies
Inside your project virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install sqlalchemy flask flask-sqlalchemy requests pytest
```

Do not create a nested virtual environment if you are reusing an existing project environment. Keep secrets in environment variables or another untracked configuration source.

### Suggested workflow
1. Keep the RepoExplorer project in its own directory.
2. Follow one daily lesson per 90-minute session, completing the practical build and deliverable.
3. Run automated tests offline; mock GitHub responses instead of relying on live network calls.
4. Keep the schema, API contract, commands and design decisions in your project README.

### Scope discipline
Build the small RepoExplorer vertical slice described in the lessons. Do not turn it into a generic framework, do not pass raw GitHub payloads through as your own contract, and do not use `create_all()` as a substitute for schema migrations on an existing database. The daily Markdown lessons are the teaching source of truth; current SQLAlchemy 2.x docs take precedence over older tutorial syntax.
