# Week 6 Revision — HTTP and API Clients

## HTTP
- Request: method, URL, headers, query parameters, optional body.
- Response: status code, headers, optional body.
- `GET` retrieves; `POST` submits/creates; `PUT` replaces; `PATCH` partially updates; `DELETE` requests removal.
- `2xx` success, `3xx` redirect, `4xx` request/client issue, `5xx` server issue.
- HTTPS protects traffic in transit with TLS; it does not guarantee correct application behaviour.

## REST and JSON
- REST is an architectural style; JSON is a data format.
- Path identifies a resource; query parameters refine/filter a request.
- JSON object/list map to Python dict/list.
- Missing and null fields are different; use `.get()` and validate shape.
- Read endpoint docs for auth, parameters, response shape, pagination and errors.

## Requests
```python
response = requests.get(url, params=params, headers=headers, timeout=10)
response.raise_for_status()
payload = response.json()
```
- Always set a finite timeout.
- Handle timeout, connection, HTTP and JSON-decoding errors separately where useful.
- Validate response structure.
- Do not convert all errors into empty results.

## Pagination
- APIs may cap page size.
- Follow documented page parameters or Link relations.
- Stop when requested limit is reached or no next page exists.
- Never return more results than the user requested.

## Rate limits and authentication
- Inspect `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After` where present.
- A 403 is not automatically a rate-limit response.
- Stop politely when limited; avoid aggressive retries.
- Optional token via `GITHUB_TOKEN`; use bearer Authorization header.
- Never commit, print, log or put tokens in URLs.
- Use least privilege.

## Testing
- Mock the external HTTP boundary, not the parsing/business logic.
- Test success, empty results, optional fields, timeout, connection error, HTTP error, malformed JSON, bad shape, rate limits and pagination.
- Keep tests deterministic and independent.

## Glossary
- **HTTP:** protocol for request/response communication.
- **Endpoint:** API URL/method combination that provides an operation.
- **Header:** metadata associated with a request or response.
- **Status code:** numeric outcome indicator in an HTTP response.
- **REST:** architectural style commonly used for resource-oriented APIs.
- **JSON:** text-based structured data format.
- **Pagination:** dividing a large result set into pages.
- **Rate limit:** service-imposed bound on request volume.
- **Bearer token:** credential presented in an Authorization header.
- **Timeout:** upper bound on waiting for a network operation phase.
- **Mock:** controlled substitute for an external dependency in a test.
- **Idempotent:** repeated identical requests have the same intended effect as one request.
