# Week 6, Day 6 — RepoExplorer I — consume the GitHub API

**Session target:** 90 minutes  
**Goal:** Build a reliable Python client for a real public API and trace every part of the request/response cycle.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## The engineering brief

Build **RepoExplorer**, a command-line Python application that fetches public GitHub repository information. The first version accepts `owner` and `repo`, requests the repository resource, and displays a small summary: full name, description, stars, forks, open issues, default branch and HTML URL. This is not a web scraper. It is an API client.

The endpoint is `GET https://api.github.com/repos/{owner}/{repo}`. GitHub documents the required path parameters, recommended `Accept` header and response codes. Public repository metadata can be requested without authentication, but authentication changes rate-limit allowances and access to private resources.

## Trace the request

```python
import requests

url = "https://api.github.com/repos/octocat/Hello-World"
headers = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2026-03-10",
}
response = requests.get(url, headers=headers, timeout=10)
print(response.status_code)
print(response.headers.get("content-type"))
print(response.text[:500])
```

The method is GET. The URL identifies the resource. Headers communicate representation and API-version preferences. There is no request body for this read. The server processes the request and returns a status, headers and body. The body is JSON text; `response.json()` parses it into Python dictionaries, lists, strings, numbers, booleans and `None`. Parsing is not validation: a successful JSON parse does not guarantee every expected key exists or has the type your program expects.

## Handle failures as distinct cases

A professional client does not assume every request returns the happy-path JSON object. A `requests` timeout is a transport-level failure. A `404` is a valid HTTP response saying the requested repository was not found or is not visible to the caller. A `403` may indicate insufficient permission or a rate-limit restriction; inspect the response body and `X-RateLimit-*` headers rather than guessing. A `401` means authentication is missing or invalid for an endpoint that requires it. A `5xx` indicates a server-side problem and may be transient. Invalid JSON is a separate parsing failure.

```python
try:
    response = requests.get(url, headers=headers, timeout=10)
except requests.Timeout:
    print("The request timed out. Try again later.")
except requests.RequestException as exc:
    print(f"Network/request failure: {exc}")
else:
    if response.status_code == 404:
        print("Repository not found or not accessible.")
    elif response.status_code == 403:
        print("Forbidden or rate limited; inspect response headers.")
    elif response.status_code >= 500:
        print("GitHub is reporting a server-side problem.")
    else:
        response.raise_for_status()
        data = response.json()
        print(data.get("full_name", "Unknown repository"))
```

For the finished implementation, avoid treating all 403 responses as rate limits. Inspect `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `Retry-After` where present, and the error message. Do not hammer the API in a retry loop. Back off on temporary failures and respect the documented rate limits. Never print tokens into logs. If using a token, load it from an environment variable and send it in the Authorization header.

## Pagination and data volume

Some endpoints return paginated collections. GitHub exposes pagination information through the `Link` response header; clients should follow the `next` link rather than assume every endpoint uses the same page count. A single repository endpoint is not paginated, but its issues, commits and contributors endpoints can be.

## Debugging lab

The starter implementation intentionally has these defects for the learner to discover: no timeout; assumes every status is 200; calls `.json()` without handling invalid JSON; assumes `description` is always a string; prints the full headers including potentially sensitive data; retries 403 immediately forever. Fix each defect and explain the failure mode.

## Deliverable

A CLI command such as `python repoexplorer.py octocat Hello-World` with clear output, useful errors, a timeout, safe optional token handling, and tests that mock HTTP responses. No token is required for the public-repository happy path.

**Checkpoint:** explain request method, URL, headers, query parameters, body, response status, response headers and JSON body using your own RepoExplorer request.

## Assigned lecture and learning resources

- [Corey Schafer — Python Requests Tutorial](https://www.youtube.com/watch?v=tb8gHvYlCFs) — Requests, headers, parameters, JSON, POST and authentication.
- [GitHub REST — Get a repository](https://docs.github.com/en/rest/repos/repos#get-a-repository) — Exact endpoint, path parameters, headers and response shape.
- [GitHub REST — Rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) — Rate-limit headers and recovery.
- [GitHub REST — Pagination](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api) — Link headers and page parameters.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical build — make the GitHub client resilient

Build the GitHub-facing part as a separate module, `github_client.py`. The Flask app must not contain raw Requests calls.

1. Accept `owner` and `repo`; construct the documented GitHub endpoint safely.
2. Set an explicit timeout. Set an appropriate `Accept` header and a descriptive user agent.
3. Call `raise_for_status()` or handle status codes explicitly. Distinguish 401/403, 404, 429/rate-limit responses, 5xx responses, connection failures and timeouts.
4. Parse JSON only after checking the response is successful and has the expected content.
5. Extract only fields the application needs. Do not store the entire upstream response blindly.
6. Read rate-limit headers and provide a useful message when the limit is exhausted. Do not retry indefinitely.
7. Mock HTTP responses in tests; tests should not depend on GitHub being online.

**Deliverable:** a command-line fetcher, a tested client module, and a short failure matrix mapping upstream failures to user-facing behaviour.

**Debugging challenge:** test a repository that does not exist, an invalid owner/repository path, a simulated timeout and a malformed JSON response. Explain why each is a different failure class.
