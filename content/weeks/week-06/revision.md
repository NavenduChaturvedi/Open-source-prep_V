# Week 6 Revision — SQLAlchemy and REST APIs

## SQLAlchemy 2.x foundations
- **Engine:** long-lived connection factory and pool manager.
- **Session:** unit of work that tracks loaded objects, coordinates SQL and manages a transaction boundary.
- **Model/mapped class:** describes a table; an instance represents a row.
- **Core vs ORM:** the ORM is built on Core. Both still rely on understanding relational tables, keys, constraints and transactions.
- Prefer SQLAlchemy 2.x typed mappings and `select()` statements.
- `echo=True` reveals generated SQL while learning; turn it off for normal operation.
- `Base.metadata.create_all(engine)` creates missing tables; it does **not** migrate existing tables.

```python
from sqlalchemy import select
from sqlalchemy.orm import Session

with Session(engine) as session:
    stmt = select(Repository).where(Repository.owner == "octocat")
    repositories = session.scalars(stmt).all()
```

## Models, keys and relationships
- Primary key: identifies each row.
- `ForeignKey`: database-level referential integrity.
- `relationship()`: ORM navigation between mapped objects; not a substitute for the foreign key.
- `UniqueConstraint` / unique columns protect natural keys such as `Repository.full_name` even if application validation is missed.
- Use a junction table for many-to-many relationships when the relationship needs constraints or queries.
- Understand lazy versus eager loading and watch for N+1 query patterns.

## Sessions and transactions
- `add()` stages an object; `flush()` sends pending SQL inside the transaction without committing; `commit()` flushes and commits; `rollback()` abandons uncommitted work.
- Wrap operations that must succeed together — such as updating a repository and appending its snapshot — in one transaction.
- Roll back after an exception before re-raising or returning control.
- A commit makes changes durable according to the database's guarantees; an in-memory object is not proof of persistence.

```python
with Session(engine) as session:
    try:
        repo = session.scalars(
            select(Repository).where(Repository.full_name == full_name)
        ).one_or_none()
        if repo is None:
            repo = Repository(owner=owner, name=name, full_name=full_name)
            session.add(repo)
        repo.stars = stars
        session.flush()
        session.add(Snapshot(repository_id=repo.id, stars=stars))
        session.commit()
    except Exception:
        session.rollback()
        raise
```

## Flask integration
- Use an application factory (`create_app()`) and initialize the extension with `db.init_app(app)`.
- Flask-SQLAlchemy scopes the session to the application context; do not access `db.session` outside a valid context.
- Keep environment-specific configuration outside source control; use a separate test database.
- `db.create_all()` is acceptable for initial local setup or isolated tests, not production schema evolution. Use versioned migrations for existing databases.
- Keep routes thin: validate input, call a service layer, return JSON.

## REST API contract
- A resource-oriented path identifies a resource; HTTP methods carry intent.
- `GET` is safe; `PUT` is idempotent; `POST` is not generally idempotent without an idempotency/deduplication rule.
- Request parts: method, target URL/path, headers, query parameters, optional body.
- Response parts: status code, headers, optional representation body.
- Status codes are part of the contract: use 2xx success, 3xx redirects, appropriate 4xx client errors and 5xx server failures.
- Do not return `200 OK` with an error object for a missing resource.
- Validate input at the boundary and avoid exposing raw exceptions, stack traces or database internals.
- OpenAPI gives a machine-readable description of paths, parameters, responses and schemas.

## GitHub API client
- Use `GET https://api.github.com/repos/{owner}/{repo}` for one repository; do not scrape HTML.
- Set a finite timeout, an explicit `Accept` header and a descriptive `User-Agent`.
- Treat failures as distinct classes: timeout/connection failure, 401/403, 404, 429/rate limit, 5xx, invalid JSON and unexpected response shape.
- A 403 is not automatically a rate limit: inspect the body and `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `Retry-After` where present.
- Do not retry 403 responses forever; back off politely and respect limits.
- Follow pagination through the `Link` header's `next` relation or the documented page mechanism; stop at the requested limit or when no next page exists.
- Parse JSON only after checking success and content; validate fields before using them.
- Map upstream 404 to a useful local 404, and timeout/5xx outages to controlled 502/503-style errors.

## Testing and debugging
- Unit-test persistence with an isolated database, including duplicate handling and transaction rollback.
- Test Flask routes with Flask's test client: success, not-found, invalid input and upstream failures.
- Mock only the external HTTP boundary so parsing, validation, service logic and persistence still run.
- Keep tests deterministic and independent of live GitHub access.
- Explain one end-to-end trace: incoming route → validation → service → GitHub client → SQLAlchemy write → JSON response.

## Common mistakes
1. Treating the ORM as a replacement for relational modelling or SQL knowledge.
2. Relying on `create_all()` to alter existing tables after a model change.
3. Calling `add()` without committing, or committing each step of a logical operation separately.
4. Forgetting to roll back a failed session.
5. Returning HTTP 200 for error responses.
6. Passing raw GitHub payloads through as a public contract.
7. Assuming every non-2xx response is the same failure.
8. Retrying rate-limited requests indefinitely or logging tokens.
9. Writing tests that depend on the live GitHub API.
10. Leaving HTTP parsing or database connection setup inside route handlers.

## Glossary
- **ORM:** object-relational mapping layer over relational tables.
- **Engine:** connection factory and pool manager.
- **Session:** unit of work and transaction boundary.
- **Flush:** send pending SQL within the current transaction without committing.
- **Migration:** versioned, reviewable schema change.
- **Application factory:** function that constructs and configures a Flask app.
- **REST:** architectural style using resources and HTTP semantics.
- **Idempotent:** repeating an operation has the same intended effect as doing it once.
- **OpenAPI:** machine-readable API contract description.
- **Mock:** controlled substitute for an external dependency in tests.
- **Rate limit:** service-imposed bound on request volume.
