# Week 6 — HTTP, APIs and GitHub API Explorer

## Mission
Move from local programs to programs that communicate with services over the network. You will learn the HTTP request/response model and build a small, robust client for GitHub's REST API.

## Learning outcomes
By the end of this week, you can:
1. Explain client/server communication and the roles of HTTP requests and responses.
2. Distinguish methods, paths, headers, query parameters, status codes and response bodies.
3. Explain the purpose of common HTTP methods and status-code families.
4. Read JSON API responses and validate the shape before using them.
5. Use Python `requests` with timeouts and deliberate error handling.
6. Implement pagination and avoid assuming the first response contains all results.
7. Handle API rate limits and optional authentication without leaking credentials.
8. Test API client behaviour using mocked responses rather than relying on live network calls.
9. Build and document a useful GitHub repository search CLI.

## Project: gh-explorer
Example interface:

```powershell
py -m gh_explorer search "data visualization" --language Python --limit 10
py -m gh_explorer repo pallets/flask
py -m gh_explorer search "machine learning" --limit 30
```

Expected repository fields:
- full name;
- description (with a safe fallback when absent);
- primary language;
- stars;
- open issue count;
- repository URL;
- last updated timestamp.

## Acceptance criteria
- Uses GitHub REST API endpoints, not HTML scraping.
- Sets an explicit `Accept` header and a useful `User-Agent`.
- Uses a finite timeout for every network request.
- Checks HTTP status and handles network, timeout, and JSON-decoding failures.
- Validates response shape before indexing fields.
- Supports a requested result limit and follows pagination as needed.
- Detects and explains rate-limit responses using response headers.
- Supports optional token authentication from an environment variable; no hard-coded secrets.
- Tests client logic with mocked HTTP responses.
- README explains setup, commands, authentication, rate limits and limitations.

## Suggested layout

```text
gh-explorer/
  gh_explorer/
    __init__.py
    __main__.py
    cli.py
    client.py
    models.py
  tests/
    test_client.py
    test_cli.py
  .gitignore
  requirements.txt
  README.md
```

Adapt the existing TaskForge structure if useful, but keep this as a separate small project. Do not overbuild it.
