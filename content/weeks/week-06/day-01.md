# Day 1 — HTTP: the request/response model

## Today’s target
Understand what actually happens when a program asks a server for information.

## Lecture (45 min)

### 1. Client and server
A client initiates a request. A server receives it, performs work, and returns a response. A browser is one kind of client; a Python script can be another.

For an API request, the client typically sends:
- method: what kind of operation is requested;
- URL: server and resource path;
- headers: metadata about the request;
- query parameters: filters or options;
- optional body: data sent to the server.

The server responds with:
- status code;
- response headers;
- optional response body.

### 2. Anatomy of a request
Example:

```http
GET /search/repositories?q=language:python HTTP/1.1
Host: api.github.com
Accept: application/vnd.github+json
User-Agent: gh-explorer/1.0
```

The method is GET. The path identifies the endpoint. The query string supplies search criteria. Headers communicate preferences and client identity.

### 3. Common methods
- `GET`: retrieve a representation; should not change server state.
- `POST`: submit data or request creation/action.
- `PUT`: replace a resource representation.
- `PATCH`: partially modify a resource.
- `DELETE`: request removal.

Do not infer that a method is safe just from what a UI button says. Understand the API contract.

### 4. Status codes
Useful groups:
- `2xx`: request succeeded.
- `3xx`: redirection.
- `4xx`: client/request-side problem, such as missing resource, bad input or authentication failure.
- `5xx`: server-side failure.

Examples: `200 OK`, `201 Created`, `204 No Content`, `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500 Internal Server Error`, `503 Service Unavailable`.

A status code is not the whole story: inspect response headers and body too.

### 5. Headers and content types
`Content-Type` describes the representation in the body. `Accept` tells the server what response representation the client prefers. APIs commonly use JSON, but do not assume every response is valid JSON.

### 6. HTTPS
HTTPS protects HTTP traffic in transit using TLS. It helps provide confidentiality and server authentication. It does not prove that an API's data is correct or that your application handles it safely.

## Guided practice (20 min)
Use browser developer tools or a safe public API documentation example to identify:
1. method;
2. URL path;
3. query parameters;
4. request headers;
5. response status;
6. response headers;
7. response body.

Do not send credentials or private data during this exercise.

## Independent exercise (15 min)
For each scenario, choose a likely method and explain why:
- search public repositories;
- retrieve one repository;
- create an issue;
- edit an issue title;
- delete a test resource in an API designed for that purpose.

## Review / evidence (10 min)
Draw or describe one complete request/response exchange and define each part.

## Exit check
What is the difference between a request header and a query parameter?
