# Week 6 — Resource map

**Theme:** SQLAlchemy, REST APIs and RepoExplorer.

**Prerequisite assumption:** relational modelling and ordinary SQL are already covered in DBMS. Use the daily lesson as a build guide. Read docs when a concrete implementation task needs them; do not turn the week into a documentation-reading exercise. Current official docs take precedence over older tutorial syntax.

## Day 1: From SQL tables to Python objects
- [Corey Schafer — Flask database with Flask-SQLAlchemy](https://www.youtube.com/watch?v=cYWiDiIUxQc) — A practical ORM walkthrough. It is older and uses earlier SQLAlchemy patterns in places; use it for the mental model, then follow current SQLAlchemy 2.x docs for syntax.
- [SQLAlchemy 2.0 ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html) — Current model, engine, session, insert and select examples.
- [SQLAlchemy Unified Tutorial](https://docs.sqlalchemy.org/en/20/tutorial/) — The deeper reference for Core and ORM.

## Day 2: Designing models, keys and relationships
- [SQLAlchemy ORM Quick Start — relationships](https://docs.sqlalchemy.org/en/20/orm/quickstart.html) — Follow the User/Address mapping and relationship sections.
- [Flask-SQLAlchemy Quick Start](https://flask-sqlalchemy.palletsprojects.com/en/stable/quickstart/) — Flask extension setup, models and app context.
- [Corey Schafer — Flask database tutorial](https://www.youtube.com/watch?v=cYWiDiIUxQc) — Watch the model/database sections; translate old query syntax to SQLAlchemy 2.x.

## Day 3: Sessions, CRUD and transaction boundaries
- [SQLAlchemy Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) — Identity map, transaction lifetime, commit and rollback.
- [SQLAlchemy ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html) — Add, select, join, update and delete patterns.
- [Corey Schafer — Flask database tutorial](https://www.youtube.com/watch?v=cYWiDiIUxQc) — Focus on creating, querying and committing records.

## Day 4: Putting SQLAlchemy inside Flask
- [Flask-SQLAlchemy Quick Start](https://flask-sqlalchemy.palletsprojects.com/en/stable/quickstart/) — Current extension initialization, application context and create_all limitations.
- [Flask Application Factories](https://flask.palletsprojects.com/en/stable/patterns/appfactories/) — Extension initialization with init_app.
- [Flask-Migrate documentation](https://flask-migrate.readthedocs.io/en/latest/) — Why schema changes need migrations.

## Day 5: REST is a contract, not a URL naming trick
- [MDN — HTTP request methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods) — Method semantics, safety and idempotency.
- [MDN — HTTP messages](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Messages) — Request and response structure.
- [MDN — HTTP status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status) — Status code classes and meanings.
- [OpenAPI Specification 3.1.1](https://spec.openapis.org/oas/v3.1.1.html) — Formal API description.

## Day 6: RepoExplorer I — consume the GitHub API
- [Corey Schafer — Python Requests Tutorial](https://www.youtube.com/watch?v=tb8gHvYlCFs) — Requests, headers, parameters, JSON, POST and authentication.
- [GitHub REST — Get a repository](https://docs.github.com/en/rest/repos/repos#get-a-repository) — Exact endpoint, path parameters, headers and response shape.
- [GitHub REST — Rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) — Rate-limit headers and recovery.
- [GitHub REST — Pagination](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api) — Link headers and page parameters.

## Day 7: RepoExplorer II — design and test an API contract
- [Flask REST API tutorial — Dave Gray](https://www.youtube.com/watch?v=z3YMz-Gocmw) — A focused Flask REST API build with CRUD, JSON and request parsing.
- [OpenAPI Specification 3.1.1](https://spec.openapis.org/oas/v3.1.1.html) — Paths, operations, parameters, request bodies, responses and schemas.
- [Flask Quickstart](https://flask.palletsprojects.com/en/stable/quickstart/) — Routes, request data and JSON responses.
- [MDN — HTTP methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods) — Check the semantics before choosing a method.
