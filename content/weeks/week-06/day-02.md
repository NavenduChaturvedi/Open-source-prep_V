# Day 2 — REST APIs, URLs and JSON contracts

## Today’s target
Read API documentation and turn an endpoint contract into a correct request.

## Lecture (45 min)

### 1. What people mean by REST
REST is an architectural style for networked systems. In everyday developer work, a “REST API” usually exposes resources through URLs and uses HTTP methods and status codes consistently.

A resource might be a repository, user, issue or comment. A resource representation is the data returned for it, often JSON.

Do not confuse REST with JSON: REST is not a data format.

### 2. Resource paths and query parameters
Examples:
- `/repos/{owner}/{repo}` — one repository.
- `/search/repositories?q=python&sort=stars` — search with filters.

Path parameters identify a resource. Query parameters refine a request, such as search terms, sorting, page number or page size.

### 3. JSON is a data contract
JSON values map naturally to Python:
- object → `dict`;
- array → `list`;
- string → `str`;
- number → `int` or `float`;
- boolean → `bool`;
- null → `None`.

Example:

```json
{
  "full_name": "pallets/flask",
  "description": "A web framework",
  "stargazers_count": 68000,
  "language": "Python"
}
```

A field can be absent or null. These are not the same. Use `.get()` and validate assumptions:

```python
description = item.get("description") or "No description provided"
```

### 4. Read documentation before coding
For each endpoint, identify:
- authentication requirements;
- accepted parameters;
- response shape;
- pagination behaviour;
- rate limits;
- possible status codes.

Do not guess field names. Documentation is the contract.

### 5. Search endpoint vs repository endpoint
The GitHub repository search endpoint returns a wrapper object containing `total_count` and an `items` array. A single-repository endpoint returns one repository object. Your code should not treat both responses as the same shape.

## Guided practice (20 min)
Read the GitHub REST documentation for:
- Search repositories;
- Get a repository.

Write down the method, path, required parameters, important response fields and documented pagination behaviour.

## Independent exercise (15 min)
Given a sample JSON object, write a Python function that safely extracts `full_name`, description, language, stars, open issues and HTML URL. Handle missing/null description and language.

## Review / evidence (10 min)
Submit a one-page endpoint contract note for both endpoints.

## Exit check
Why should code validate an API response instead of assuming every documented field is always present?
