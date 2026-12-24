# Day 5 — Rate limits, authentication and secrets

## Today’s target
Understand why APIs restrict request volume and how to use optional authentication safely.

## Lecture (45 min)

### 1. Rate limits are part of the API contract
Services protect reliability and fair access by limiting request volume. GitHub documents different limits depending on authentication and endpoint category.

For GitHub REST API responses, inspect headers such as:
- `X-RateLimit-Limit`;
- `X-RateLimit-Remaining`;
- `X-RateLimit-Reset`;
- `Retry-After` when present.

A `403` or `429` may indicate rate limiting, but do not assume every 403 is a rate-limit response. Inspect the response headers and error body.

### 2. Respond politely
When rate-limited:
- stop making requests;
- explain that the limit was reached;
- show remaining/reset information when available;
- respect `Retry-After` where applicable;
- do not run an aggressive retry loop.

For this learning CLI, report the reset time and exit. Do not implement elaborate automatic retries.

### 3. Authentication basics
A token can raise the available rate limit and permit access to private resources according to its permissions. This project only needs public repository search, so token support is optional.

Use an environment variable such as `GITHUB_TOKEN`. Send it as a bearer token in the `Authorization` header. Do not paste it into source code.

### 4. Secret handling
Never:
- commit a token;
- print a token in logs;
- put it in a README example as if it were real;
- include it in a screenshot or bug report;
- pass it in a URL query parameter.

Use a placeholder in docs:

```powershell
$env:GITHUB_TOKEN = "YOUR_TOKEN_HERE"
```

Clear it when no longer needed:

```powershell
Remove-Item Env:GITHUB_TOKEN
```

Environment variables are safer than hard-coding secrets, but they are not a complete secret-management system. Avoid sharing terminal history or screenshots containing credentials.

### 5. Least privilege
If you create a token, grant only the permissions needed. Public read-only repository search should not require broad write permissions. Do not request permissions you do not use.

## Guided practice (20 min)
Add optional token support:
- read `GITHUB_TOKEN` from the environment;
- add the Authorization header only when present;
- never print or log the value;
- ensure unauthenticated public search still works.

## Independent exercise (15 min)
Create a rate-limit error formatter that uses available headers without assuming every header exists. Test it with missing headers and a simulated 403 that is not a rate-limit response.

## Review / evidence (10 min)
Explain why a 403 alone is not enough to conclude that the rate limit has been exhausted.

## Exit check
Where should an optional GitHub token come from, and where must it never be stored?
