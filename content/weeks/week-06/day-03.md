# Day 3 — Python requests and error handling

## Today’s target
Make a real HTTP request from Python and handle failure without crashing unpredictably.

## Lecture (45 min)

### 1. A first request
Install Requests into the project environment:

```powershell
.\.venv\Scripts\python.exe -m pip install requests
```

Example:

```python
import requests

response = requests.get(
    "https://api.github.com/repos/pallets/flask",
    headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "gh-explorer/1.0",
    },
    timeout=10,
)
response.raise_for_status()
repository = response.json()
```

### 2. Why timeouts are mandatory
A network request can stall. A timeout puts a bound on how long your program waits. Choose a finite value appropriate to the task. Requests supports a connect/read timeout tuple, for example `timeout=(3.05, 10)`.

A timeout is not a guarantee that the whole operation takes exactly that many seconds; understand it as limits for connection and waiting for response data.

### 3. Error categories
Requests exposes useful exception types:
- `requests.exceptions.Timeout`;
- `requests.exceptions.ConnectionError`;
- `requests.exceptions.HTTPError`;
- `requests.exceptions.RequestException`.

`raise_for_status()` raises for unsuccessful HTTP status codes. Catch exceptions at a layer that can translate them into a useful application-level error.

### 4. JSON decoding and response shape
A successful HTTP response is not guaranteed to contain valid JSON. JSON parsing can fail. Even valid JSON can have the wrong shape.

```python
try:
    payload = response.json()
except requests.exceptions.JSONDecodeError as exc:
    raise ApiError("The server returned invalid JSON") from exc

if not isinstance(payload, dict):
    raise ApiError("Unexpected API response format")
```

Use your own small exception type (`ApiError`) if it makes the CLI and tests clearer.

### 5. Avoid swallowing errors
This is bad:

```python
try:
    ...
except Exception:
    return []
```

It turns “the service is down”, “authentication failed” and “there are no results” into the same fake success. Preserve useful context and report the actual problem.

## Guided practice (20 min)
Write a function to retrieve one public repository. Include headers, timeout, status checking, JSON decoding and response-shape validation. Print only a few selected fields.

## Independent exercise (15 min)
Write down the user-facing message your CLI should show for:
- no internet connection;
- request timeout;
- repository not found;
- API returns invalid JSON;
- unexpected response shape.

## Review / evidence (10 min)
Show one successful response and one deliberately handled failure.

## Exit check
Why is `timeout=10` a better default than allowing a request to wait indefinitely?
