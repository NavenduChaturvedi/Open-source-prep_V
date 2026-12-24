# Day 4 — Search, pagination and result limits

## Today’s target
Build repository search that can retrieve more than one page without requesting more data than the user asked for.

## Lecture (45 min)

### 1. Search parameters
GitHub's repository search endpoint accepts a `q` search expression and additional parameters such as sort, order, per-page and page. The query itself can include qualifiers such as `language:Python`.

Example conceptual request:

```text
GET /search/repositories?q=data+visualization+language:Python&sort=stars&order=desc&per_page=10&page=1
```

Encode query parameters through the HTTP library's `params` argument rather than manually concatenating strings.

### 2. Pagination
Many APIs cap the number of items returned per response. A response may include pagination links in its `Link` header. Some APIs also document page/per-page parameters.

Never assume one response contains every matching item.

For this project:
- accept a user limit, for example 1–50;
- request no more than the API's documented per-page maximum;
- follow documented pagination until the requested limit is reached or no next page remains;
- stop promptly when enough results have been collected.

### 3. Link headers
The HTTP `Link` header can contain relations such as `next`, `last`, `prev` and `first`. Do not parse it with a naive `split(",")` if you can use a robust approach. For a small GitHub search client, you may use the documented `page` parameter and stop based on returned item counts/known limits, or implement a small tested parser for the Link header.

### 4. Defensive result handling
The search response has an `items` list. Validate that it is a list, and validate each item before extracting fields. A malformed item should not crash the whole output unexpectedly.

### 5. Respect API limits
Do not send rapid repeated requests in a tight loop. Request only what you need, cache nothing sensitive, and stop when the requested result count is satisfied.

## Guided practice (20 min)
Implement a `search_repositories(query, limit=10, language=None)` function. Use `params`, request bounded pages, and return no more than `limit` normalised repository records.

## Independent exercise (15 min)
Test limits of 1, 10, 30 and 50. Verify that the returned list never exceeds the requested limit and that a zero, negative or excessive limit is rejected clearly.

## Review / evidence (10 min)
Record the request parameters for two pages and explain the stopping condition.

## Exit check
Why is pagination a correctness issue, not merely a performance optimisation?
