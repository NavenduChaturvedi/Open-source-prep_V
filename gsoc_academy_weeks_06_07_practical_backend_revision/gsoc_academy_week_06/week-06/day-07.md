# Week 6, Day 7 — RepoExplorer II — design and test an API contract

**Session target:** 90 minutes  
**Goal:** Turn the external API client into a small documented service with stable responses.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## Separate the client from the service

RepoExplorer now has a command-line client that calls GitHub. In this lesson, expose a small local Flask API that your own frontend or another program can call. The Flask API is not GitHub's API; it is your service and should have its own clear contract.

A first endpoint might be `GET /api/repositories/<owner>/<name>`. It validates the path, calls a service function, maps the external GitHub result into a smaller response schema, and returns JSON. Do not pass the entire GitHub payload straight through unless your API explicitly promises to mirror it. External payloads can change and contain dozens of fields your clients do not need.

```python
from flask import Flask, jsonify

app = Flask(__name__)

@app.get("/api/health")
def health():
    return jsonify({"status": "ok"}), 200
```

Build the repository route using a separate function such as `fetch_github_repository(owner, name)`. The route should not contain all HTTP, parsing and error logic. This makes the service testable by injecting or mocking the network client.

## Specify before implementing

Create an OpenAPI document with: `openapi`, `info`, `servers`, `paths`, operations, parameters, response codes, media types and schemas. Document a 200 response with fields such as `full_name`, `description`, `stars`, `forks`, `open_issues`, `default_branch` and `html_url`. Document 404 for missing repositories, 429 for your own service's throttling policy if implemented, and 502/503 when an upstream dependency is unavailable. Be precise: if GitHub returns 404, your service may map it to 404; if GitHub is temporarily unavailable, your service should not pretend the repository itself does not exist.

OpenAPI is a machine-readable interface description. It can power documentation, client generation and test tooling. It is not a replacement for thoughtful API design. A syntactically valid OpenAPI file can still describe a confusing API.

## Test the contract

Use Flask's test client to test your routes without starting a real server. Test success, malformed path values, upstream 404, upstream 403/rate-limit behaviour, timeout, invalid upstream JSON and 5xx. Assert both status code and response shape. Use mocked network calls so tests do not depend on GitHub being online or on a rate-limit quota.

Use `curl` to inspect the running service:

```bash
curl -i http://127.0.0.1:5000/api/health
curl -i http://127.0.0.1:5000/api/repositories/octocat/Hello-World
```

`-i` includes response headers. Compare the actual status, content type and JSON body with the OpenAPI contract. If they disagree, either fix the implementation or revise the contract intentionally.

## Day-end review

- Does the route return JSON consistently?
- Are error responses stable and useful?
- Is the upstream request isolated from Flask routing?
- Are timeouts and rate limits handled?
- Are secrets kept out of source control and logs?
- Can the service be tested offline?

**Checkpoint:** a teammate should be able to call your endpoint using only the OpenAPI document, without reading your Python source.

## Assigned lecture and learning resources

- [Flask REST API tutorial — Dave Gray](https://www.youtube.com/watch?v=z3YMz-Gocmw) — A focused Flask REST API build with CRUD, JSON and request parsing.
- [OpenAPI Specification 3.1.1](https://spec.openapis.org/oas/v3.1.1.html) — Paths, operations, parameters, request bodies, responses and schemas.
- [Flask Quickstart](https://flask.palletsprojects.com/en/stable/quickstart/) — Routes, request data and JSON responses.
- [MDN — HTTP methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods) — Check the semantics before choosing a method.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical build — complete the vertical slice

Connect the pieces: Flask route → service layer → GitHub client → SQLAlchemy persistence → JSON response.

1. Implement `POST /api/repositories/<owner>/<repo>/refresh` end to end.
2. Mock GitHub in automated tests. Prove that a successful upstream response updates the repository and adds a snapshot.
3. Prove that a GitHub 404 becomes a useful local 404, while a GitHub outage becomes a controlled 502/503-style response rather than a traceback.
4. Add one test for rate limiting and one for a timeout.
5. Write an OpenAPI description for the endpoints and response schemas.
6. Run the service locally and use `curl` or an API client to exercise the endpoints.
7. Review the code for secrets, unbounded retries, raw exception leakage and duplicated business logic.

**Deliverable:** a working, documented RepoExplorer backend with tests that run offline. Record one request from the incoming HTTP call through to the database write and outgoing response.
