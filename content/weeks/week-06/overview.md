# Week 6 — SQLAlchemy and REST APIs

**Duration:** 7 sessions × 90 minutes  
**Project:** RepoExplorer — a SQLAlchemy-backed Flask service and GitHub API client

## Mission
Turn existing relational database knowledge into a working Python backend. You will map tables to SQLAlchemy 2.x models, enforce relationships and transaction boundaries, expose a small Flask API, and build a resilient client for the public GitHub REST API. The focus is implementation, debugging, automated tests and evidence — not relearning introductory DBMS theory.

## Prerequisites
- DBMS fundamentals: tables, rows, primary and foreign keys, joins, constraints and transactions.
- Python functions, modules, exceptions, virtual environments and pytest.
- Willingness to read current SQLAlchemy 2.x documentation; older tutorials are conceptual references only where their syntax differs.

## Learning outcomes
By the end of this week, you can:
1. Explain what SQLAlchemy Core and the ORM each provide, and configure a SQLAlchemy 2.x engine and session.
2. Map RepoExplorer domain data to models with keys, uniqueness constraints and relationships.
3. Use session transactions and rollback to keep multi-table operations atomic.
4. Integrate SQLAlchemy with a Flask application factory and explain why `create_all()` is not a migration strategy.
5. Design and test REST resources with clear methods, status codes and response contracts.
6. Build a GitHub API client with timeouts, distinct failure handling, rate-limit awareness and pagination.
7. Test API behaviour offline with mocked HTTP boundaries and describe the service contract with OpenAPI.
8. Debug and explain one request from an incoming Flask call through service logic and persistence to the response.

## Project: RepoExplorer
Build a small backend that stores repositories and timestamped snapshots of their GitHub metadata.

Core capabilities:
- persist repositories and snapshots with SQLAlchemy models and relationships;
- update a repository and append a snapshot inside one tested transaction;
- expose repository list/detail/refresh routes with stable JSON contracts;
- fetch public GitHub repository metadata through an isolated client module;
- validate response shape and map upstream failures to useful local errors;
- document the API with OpenAPI and test it without live network access.

## Weekly evidence
- Working SQLAlchemy models, seed/query script and duplicate-repository test.
- Persistence service with transaction rollback test.
- Flask application factory, routes and offline test-client tests.
- GitHub client module, mocked failure tests and documented failure mapping.
- OpenAPI description and a short vertical-slice trace through the running service.

The daily lessons are the teaching source of truth. Use the Week 6 resource map when a concrete implementation task needs documentation.
