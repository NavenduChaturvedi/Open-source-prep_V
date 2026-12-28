# Week 6, Day 5 — REST is a contract, not a URL naming trick

**Session target:** 90 minutes  
**Goal:** Design resources and HTTP behaviour so a client can use the API predictably.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## What an API contract gives a client

An API is a boundary: one program exposes capabilities and another program uses them without depending on internal implementation. A REST-style HTTP API represents resources with identifiers (usually URLs) and uses HTTP semantics to operate on them. A client should not need to know whether the server uses SQLite, PostgreSQL, an ORM or handwritten SQL.

A resource is a concept such as a repository, not an action named `getRepoData`. Prefer resource-oriented paths:

- `GET /api/repositories` — list repositories.
- `GET /api/repositories/42` — retrieve one repository.
- `POST /api/repositories` — create a repository entry.
- `PUT /api/repositories/42` — replace a resource representation.
- `PATCH /api/repositories/42` — partially modify it.
- `DELETE /api/repositories/42` — remove it.

The method carries intent. `GET` should be safe: it must not cause a requested state change. `PUT` is idempotent: repeating the same request should leave the resource in the same state as performing it once. `POST` is not generally idempotent; repeating a create request can create duplicates unless the API uses an idempotency key or another deduplication rule. These are not stylistic preferences; they affect retries, caching and client behaviour.

## Anatomy of an HTTP exchange

A request has a method, target, headers and sometimes a body. Headers carry metadata such as `Accept`, `Content-Type`, authorization and caching instructions. Query parameters refine a request, for example `?sort=stars&per_page=20`. A JSON body carries structured input for create/update operations. The response has a status code, headers and often a representation body.

Do not confuse path parameters, query parameters, headers and body. `owner` and `repo` identify the GitHub resource path; `per_page` controls the result size; `Accept` asks for a representation; a JSON body submits data. Each belongs in a different part of the request.

## Status codes are part of the interface

Use 2xx for successful outcomes (`200 OK`, `201 Created`, `204 No Content`); 3xx for redirection; 4xx when the request cannot be fulfilled as sent (`400 Bad Request`, `401 Unauthorized` meaning missing/invalid authentication, `403 Forbidden`, `404 Not Found`, `409 Conflict`, `422 Unprocessable Content`, `429 Too Many Requests`); and 5xx for server-side failures (`500`, `502`, `503`, `504`). The exact code depends on the endpoint contract. Do not return `200` with `{"error": "not found"}` for a missing resource.

## Statelessness and representations

Statelessness means each request contains the information needed to understand it; the server does not rely on hidden conversational context from the previous request. It does not mean the server has no database or no sessions in every possible implementation. JSON is a common representation, not REST itself. A well-designed response includes stable fields, clear types and useful error messages.

## Exercise

Write the contract for RepoExplorer's `GET /api/repositories/{owner}/{name}`. Specify path parameters, optional query parameters, success response fields, and 400/404/429/5xx behaviour. Then explain which parts would change if the server switched from SQLite to PostgreSQL. Ideally, none of the client-facing contract should need to change.

**Checkpoint:** defend your method choice and status code for each operation. If you cannot, the API contract is not finished.

## Assigned lecture and learning resources

- [MDN — HTTP request methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods) — Method semantics, safety and idempotency.
- [MDN — HTTP messages](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Messages) — Request and response structure.
- [MDN — HTTP status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status) — Status code classes and meanings.
- [OpenAPI Specification 3.1.1](https://spec.openapis.org/oas/v3.1.1.html) — Formal API description.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical build — design the API contract before the route

Write an API contract for RepoExplorer before implementing it. Include method, path, parameters, request body (if any), success response and failure responses.

Implement and test these endpoints:

- `GET /api/repositories` — list saved repositories; support `?sort=stars` and a bounded `?limit=`.
- `GET /api/repositories/<owner>/<repo>` — return one saved repository or a clear 404.
- `POST /api/repositories/<owner>/<repo>/refresh` — trigger a refresh and return the updated summary.
- `GET /health` — report that the service is alive without exposing secrets or database credentials.

Use appropriate status codes. Validate input at the boundary. Do not return raw exception text or database internals to clients. Test each route with the Flask test client and inspect the JSON response shape.

**Deliverable:** an API contract table, working routes and tests for both successful and failed requests. Explain one decision where the HTTP method or status code communicates behaviour to the client.
