# Day 6 — Mocked API tests and resilient client design

## Today’s target
Test network-client behaviour deterministically without depending on GitHub being online.

## Lecture (45 min)

### 1. Why not call the live API in every test?
Live tests are slow and can fail because of internet outages, rate limits, service changes or credentials. Most client logic should be tested with controlled responses.

### 2. Inject or patch the HTTP boundary
Keep the network boundary small. One option is to wrap `requests.get` in a client method and patch that method in tests. Another is to inject a session/client object.

Example using monkeypatch conceptually:

```python
def fake_get(url, params=None, headers=None, timeout=None):
    return FakeResponse(status_code=200, payload={"items": []})
```

The fake response should implement only what the code under test uses: `status_code`, `headers`, `json()` and `raise_for_status()`.

### 3. Test behaviours, not the internet
Cover:
- successful repository response;
- search response with an empty `items` list;
- missing optional fields;
- timeout;
- connection error;
- HTTP 404;
- rate-limit response with headers;
- malformed JSON;
- unexpected response shape;
- pagination stopping at the requested limit.

### 4. Keep tests independent
Use fixtures for fake responses and `monkeypatch` to replace the network function. Ensure each test controls its own response and does not depend on a previous test.

### 5. Avoid false confidence
A test that mocks away your entire client and asserts the mock returned what you configured proves nothing. Exercise your real parsing, validation, pagination and error translation code while mocking only the external HTTP boundary.

### 6. A clean client boundary
A useful design:
- `client.py`: HTTP requests, pagination, response validation and API errors;
- `models.py`: normalised repository record;
- `cli.py`: arguments and presentation.

Keep the architecture proportional to the project.

## Guided practice (20 min)
Write tests for success, timeout, 404 and malformed JSON. Assert both returned data and translated error behaviour.

## Independent exercise (15 min)
Add tests for missing description/language, an empty search result and stopping pagination at the requested limit. Make sure no live HTTP call occurs in the test suite.

## Review / evidence (10 min)
Run tests with networking disabled if practical, or temporarily patch the network boundary to fail if a test tries to make a real request.

## Exit check
What part of an API client should usually be mocked, and what part should remain real in a unit test?
