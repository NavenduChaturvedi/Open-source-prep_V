# Week 9, Day 3 — Regression tests: make the bug fail for the right reason

**Global day:** 59  
**Session target:** 90 minutes  
**Goal:** Write a focused regression test that fails on the unmodified baseline for the intended reason and protects the observable contract after the fix.

## Learning objectives

By the end of this session, you can:

- Explain what makes a regression test meaningful before and after a fix.
- Follow the existing test architecture, fixtures, naming and assertion style.
- Structure tests with clear arrange, act and assert phases.
- Assert observable contracts rather than private implementation trivia.
- Prove the test fails for the expected reason on the baseline and would pass only when the defect is fixed.
- Keep tests deterministic, isolated and proportionate to the issue.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study regression-test design, fixtures and red/green evidence. |
| Exercise | 45 | Write and run a focused regression test against the baseline; explain the failure. |
| Review | 15 | Check assertion strength, isolation and acceptance criteria; answer the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Regression test:** a test protecting a previously observed defect or contract from returning.
- **Red-green cycle:** first observe the new test fail for the expected reason (red), implement the fix, then observe it pass (green).
- **Arrange / act / assert (AAA):** test structure separating setup, operation under test and observable assertions.
- **Observable contract:** behaviour users or callers can rely on, such as status, URL, body, exception type or resource state.
- **Fixture:** reusable setup/cleanup provided to tests.
- **Parametrization:** running one test function across named cases.
- **Deterministic test:** same inputs and environment reliably produce the same result.
- **False positive:** test passes even though behaviour is wrong, often because assertions are too weak or mocks bypass the code under test.
- **Test isolation:** a test does not depend on order or leave shared state that changes another test.

## 1. A regression test captures a failure contract

A regression test should fail on the buggy implementation for the reason described in the reproduction, then pass after a correct fix. If it fails because of a syntax error, missing fixture or unrelated setup issue, it is not useful evidence. If it passes before the fix, it does not reproduce the regression.

Read nearby tests before writing your own. Match naming, fixture use, assertion style and parametrization conventions. On a real HTTPX candidate, use the repository's existing test infrastructure where possible; do not create a second test server or custom helper when a suitable fixture already exists under `tests/`. On the local simulation track, create a small test folder in your lab project.

At the curriculum snapshot, HTTPX tests frequently use `httpx.MockTransport(handler)` for deterministic client behaviour, and the test suite treats warnings as errors through pytest configuration. Read `pyproject.toml` and relevant nearby tests in your checkout before adding tests to the upstream repository.

## 2. Arrange, act, assert

Structure the test so a reader can identify setup, operation and expected result:

```python
from __future__ import annotations

import httpx

from contribution.lab.redirect_helper import fetch


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/start":
        return httpx.Response(302, headers={"Location": "/target"})
    if request.url.path == "/target":
        return httpx.Response(200, text="done")
    return httpx.Response(404, text="not found")


def test_fetch_follows_redirect_when_requested() -> None:
    # Arrange
    transport = httpx.MockTransport(handler)

    # Act
    response = fetch(
        "https://example.test/start",
        follow_redirects=True,
        transport=transport,
    )

    # Assert observable contract
    assert response.status_code == 200
    assert response.url == "https://example.test/target"
    assert [item.status_code for item in response.history] == [302]
    assert response.text == "done"
```

This test asserts final status, final URL, redirect history and body: all observable outcomes of the contract. It does not assert that a private helper was called or inspect internal variable names.

A useful companion checks that opt-out behaviour remains intact:

```python
def test_fetch_returns_redirect_response_when_following_is_disabled() -> None:
    response = fetch(
        "https://example.test/start",
        follow_redirects=False,
        transport=httpx.MockTransport(handler),
    )

    assert response.status_code == 302
    assert response.url == "https://example.test/start"
    assert response.history == []
```

Before the controlled fix, the first test should fail on status `302` vs expected `200`; the second should pass. That contrast shows the bug is “flag ignored”, not “redirects never work” and helps prevent a sloppy fix that breaks the opt-out.

For a real candidate, choose assertions tied to the issue contract. For an exception, assert exception type and meaningful attributes/messages only if part of the contract. For response behaviour, assert the status, headers or body that matter; do not assert every available property without reason.

## 3. Prove the test is meaningful

Run the new test against the unmodified baseline before touching production code:

```powershell
.\venv\Scripts\python.exe -m pytest contribution/lab/tests/test_redirect_helper.py -q
```

Expected red result on the controlled baseline:

```text
FAILED ...::test_fetch_follows_redirect_when_requested
assert 302 == 200
...::test_fetch_returns_redirect_response_when_following_is_disabled PASSED
```

The exact pytest summary formatting depends on version; capture your own output. Verify that the failure message is the intended behavioural mismatch, not an import error, fixture error or syntax error. Save the output under `contribution/evidence/regression-red.txt`.

Do **not** implement the fix yet if following the daily sequence; the next lesson implements it. If you need to verify the test can pass, you may temporarily edit source locally, run the test, then restore source exactly and confirm it fails again. Do not leave a speculative fix committed in this lesson.

A test that passes only because the mock is configured to return the expected answer may be testing the mock, not production code. Ensure the real code path under test is invoked. For the helper test, the helper calls the real `httpx.Client`; only network I/O is replaced by `MockTransport`. Avoid replacing the helper's own logic with a mock.

## 4. Edge cases, parametrization and determinism

Add only edge cases that follow from the contract. Consider empty input, missing optional values, invalid values, boundary sizes, cancellation, cleanup or repeated calls only when relevant. Do not turn one regression test into an unbounded matrix.

If multiple inputs share one contract, parametrize clearly:

```python
import pytest

@pytest.mark.parametrize(
    ("follow_redirects", "expected_status", "expected_path"),
    [
        pytest.param(True, 200, "/target", id="follow-enabled"),
        pytest.param(False, 302, "/start", id="follow-disabled"),
    ],
)
def test_fetch_respects_follow_redirects(
    follow_redirects: bool,
    expected_status: int,
    expected_path: str,
) -> None:
    response = fetch(
        "https://example.test/start",
        follow_redirects=follow_redirects,
        transport=httpx.MockTransport(handler),
    )
    assert response.status_code == expected_status
    assert response.url.path == expected_path
```

On the baseline, the `follow-enabled` case fails and the `follow-disabled` case passes. Both cases document the intended contract. Keep test doubles at external boundaries (network, time, filesystem) and avoid mocking internal functions unless the issue is specifically about an internal invariant.

For real HTTPX tests, check existing markers such as `network`; a contribution test should normally be deterministic and not require external network access. If an issue genuinely needs a timing or concurrency condition, design it carefully and check how nearby tests handle it.

## 5. Common mistakes and debugging

- **Test passes before the fix.** Then it does not prove the defect; inspect whether you are testing the right layer or too weak an assertion.
- **Test fails for the wrong reason.** Read the failure output; fix imports, paths and fixtures first, then re-check the behavioural failure.
- **Asserting private implementation details.** Such tests are brittle and can block valid refactors. Assert user-visible contract.
- **Over-mocking.** Mocking the component containing the bug bypasses the production path. Mock only the external boundary.
- **Unbounded scenario matrix.** Keep cases traceable to the contract; remove unrelated cases.
- **Flaky time/network dependence.** Prefer `MockTransport` or deterministic local fixtures; avoid sleeps unless testing timeout behaviour specifically.
- **Modifying the test to fit a buggy fix.** Do not weaken assertions to make code pass; fix the code or revisit acceptance criteria with evidence.
- **Stale test artifacts.** Clear caches if imports behave strangely, but do not commit caches or generated files.

**Debugging challenge:** deliberately weaken one assertion — for example, change `assert response.status_code == 200` to `assert response.status_code in (200, 302)` — and observe that the buggy baseline now passes. Restore the assertion and explain the false positive. Record why each assertion in the test is necessary.

**Checkpoint:** why is “the test is green” insufficient without knowing whether it failed before the fix? Explain using your red/green evidence.

## 6. Practical task: write and prove the regression test

### Step 1 — Inspect existing test conventions

For the simulation track, inspect `contribution/lab/` and create `contribution/lab/tests/test_redirect_helper.py` (add `__init__.py` if needed for imports). For the real-candidate track, inspect the nearest relevant test module(s) under `tests/`, their fixtures/helpers, naming, typing/import style, parametrization and pytest markers. Record why your new test belongs where you place it.

### Step 2 — Write a focused test

Write one regression test (or one parametrized function with a small relevant set of cases) using the arrangement above. It must:

- exercise the real production path under test, substituting only external boundaries;
- assert the observable contract from Day 2, including status/URL/history/body or exception as relevant;
- include a companion check ensuring unchanged behaviour is preserved where applicable;
- avoid unrelated cleanup or new dependencies.

### Step 3 — Run against the baseline and keep the red output

Run the test before implementing any production fix. Save the exact command and output in `contribution/evidence/regression-red.txt` and summarize it in `contribution/repair-log.md` or `contribution/reproduction.md`. Confirm the failure is the intended behavioural mismatch.

### Step 4 — Verify the test is not a rubber stamp

Temporarily weaken or alter one assertion or test input and observe how the result changes; restore the original test. If your track allows, use a temporary local fix solely to see green, then revert source exactly and confirm red again. Record that `git status`/diff shows no speculative production change left behind.

### Step 5 — Review independence and clarity

Run the focused test twice; confirm identical result and no dependence on test order or shared mutable state. Read the test as a reviewer: could someone understand the contract from the test alone? Update names/comments only if they improve clarity.

## Acceptance criteria

- [ ] The new regression test uses project (or lab) conventions and follows arrange/act/assert clearly.
- [ ] On the unmodified baseline it fails because of the intended behavioural mismatch, with captured output.
- [ ] The test exercises the production code path under test and mocks only appropriate boundaries.
- [ ] Assertions cover the observable contract and avoid private implementation trivia.
- [ ] Relevant companion/edge cases are included only where justified by the contract.
- [ ] The test is deterministic and isolated; repeated run gives the same result.
- [ ] A weakened-assertion experiment demonstrates why the assertions matter.
- [ ] No speculative production fix is left in the tree.

## Deliverables

- `contribution/lab/tests/test_redirect_helper.py` (or real-candidate test file) — focused regression test(s).
- `contribution/evidence/regression-red.txt` — captured pre-fix failure output.
- Updated `contribution/reproduction.md` or `contribution/repair-log.md` — why the test fails, which path it exercises and which acceptance criterion it protects.
- Short note on the assertion-weakening experiment and checkpoint answer.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX tests tree](https://github.com/encode/httpx/tree/master/tests) — test conventions and layout.
- [HTTPX redirect tests](https://github.com/encode/httpx/blob/master/tests/client/test_redirects.py) — deterministic mock-transport test patterns.
- [HTTPX test configuration](https://github.com/encode/httpx/blob/master/tests/conftest.py) — fixtures, environment cleanup and test server setup.
- [HTTPX project metadata](https://github.com/encode/httpx/blob/master/pyproject.toml) — pytest options, warning policy and markers.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — running focused tests and project expectations.
- [pytest documentation](https://docs.pytest.org/en/stable/) — assertions, discovery and test organisation.
- [pytest fixtures guide](https://docs.pytest.org/en/stable/how-to/fixtures.html) — managing reusable setup safely.
- [pytest parametrization guide](https://docs.pytest.org/en/stable/how-to/parametrize.html) — named input cases.
- [Pytest tutorial for Python testing](https://www.youtube.com/watch?v=cHYq1MRoyI0) — optional video introduction.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — contributor expectations.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- The regression test file and saved red output.
- Updated reproduction/repair notes linking the test to the acceptance criterion.
- Assertion experiment note and checkpoint answer.

## Reflection

1. Why did the test fail before the fix, and how do you know it was the intended failure?
2. Which assertion would be easiest to weaken accidentally, and what protects it?
3. What would make this test brittle or flaky in the future?
