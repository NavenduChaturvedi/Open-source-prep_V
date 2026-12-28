# Week 6, Day 4 — Putting SQLAlchemy inside Flask

**Session target:** 90 minutes  
**Goal:** Connect the ORM to a Flask application without hiding lifecycle and schema-management concerns.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## Extension setup and application lifecycle

Flask-SQLAlchemy is a Flask integration layer around SQLAlchemy. It configures the engine and manages a session scoped to Flask's application context. The modern pattern is to create the extension once, then initialize it with the application. This works cleanly with an application factory.

```python
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI="sqlite:///repoexplorer.db",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    return app
```

Models import the shared `db` object and subclass `db.Model` (or use a custom declarative base where appropriate). Routes and CLI commands run with an application context. Accessing `db.session` outside a valid context causes an error because Flask-SQLAlchemy needs to know which configured application owns the session.

## The dangerous misconception about create_all

`db.create_all()` creates tables that do not exist. It does not compare every model column with an existing table and alter that table to match. If you add a `description` column after a database file already exists, `create_all()` will not magically add it. Use migrations (commonly Alembic through Flask-Migrate) to evolve an existing schema. A migration is a versioned, reviewable change to database structure.

For a small learning project, `create_all()` is acceptable for initial local setup or isolated tests. It is not a production migration strategy. Never delete a real database simply because a model changed unless the data is disposable and you have consciously chosen a reset.

## Configuration and secrets

Keep environment-specific configuration out of source code. A local SQLite URI is fine for a toy project; production database credentials belong in environment variables or a secret manager. Do not commit credentials, API tokens or private connection strings. Use a separate test database so tests cannot damage development data.

## Practical task

Create an application factory, a `Repository` model and a `/health` route. Add a CLI command that creates the initial local schema for development. Then add a new model field and demonstrate that `create_all()` does not migrate the existing table. Write down the migration you'd need instead of silently deleting the database.

**Checkpoint:** explain why `db.init_app(app)` belongs in the factory and why application context is needed for `db.session`.

## Assigned lecture and learning resources

- [Flask-SQLAlchemy Quick Start](https://flask-sqlalchemy.palletsprojects.com/en/stable/quickstart/) — Current extension initialization, application context and create_all limitations.
- [Flask Application Factories](https://flask.palletsprojects.com/en/stable/patterns/appfactories/) — Extension initialization with init_app.
- [Flask-Migrate documentation](https://flask-migrate.readthedocs.io/en/latest/) — Why schema changes need migrations.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical build — wire persistence into a real Flask application

Integrate the models into a small Flask app using an application factory and Flask-SQLAlchemy (or the SQLAlchemy session pattern taught in this lesson). Do not create a new Flask app or database connection inside every route.

1. Create `create_app()` and initialize the database extension once.
2. Add `GET /api/repositories` to return stored repositories as JSON.
3. Add `GET /api/repositories/<owner>/<repo>` to return one repository and its latest snapshot.
4. Add `POST /api/repositories/<owner>/<repo>/refresh` to call the service layer using a mocked upstream response for now.
5. Keep route parsing, business logic and persistence in separate modules.
6. Write Flask test-client tests for success, not-found and invalid input.
7. Document how the app creates its database in development and why production schema changes require migrations rather than casually calling `create_all()`.

**Deliverable:** a small database-backed Flask API with a factory, service layer and tests. A route should be thin: validate the request, call a service, return a response.
