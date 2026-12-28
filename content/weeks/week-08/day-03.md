# Week 8, Day 3 — Execution tracing: follow a behaviour across files

**Global day:** 52  
**Session target:** 90 minutes  
**Goal:** Trace one real HTTPX behaviour through unfamiliar code using tests, navigation tools, a debugger or controlled observations, and record a reproducible path from input to result.

## Learning objectives

By the end of this session, you can:

- Explain the difference between an architecture map and a concrete execution trace.
- Choose a narrow, deterministic behaviour and find the test that demonstrates it.
- Build an ordered trace table containing inputs, state, calls, transformations and outputs.
- Use static navigation and a debugger without drowning in every line of code.
- Prove that a claimed call path is active and distinguish runtime observations from static inferences.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study tracing concepts and the verified HTTPX redirect flow. |
| Exercise | 45 | Run a focused test or probe and trace one behaviour across files. |
| Review | 15 | Check acceptance criteria, record evidence and answer the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Execution trace:** an ordered account of the path one concrete input takes through a system under stated conditions.
- **Call path:** the sequence of function or method calls actually reached for that input.
- **Stack trace:** a snapshot of active frames at an exception or pause point. It shows where execution stopped, not necessarily the root cause of the failure.
- **Node ID:** pytest's stable identifier for one test, for example `tests/client/test_redirects.py::test_redirect_301`.
- **Breakpoint:** a deliberate pause point that lets you inspect live arguments, state and branch selection.
- **Branch:** a conditional path selected by runtime values, such as whether redirects are followed.
- **Fixture:** reusable test setup or data provided to a test.
- **Observed vs inferred:** observed means seen in source execution or runtime output; inferred means deduced from naming, structure or partial evidence.
- **Test double:** an object that substitutes for a real collaborator, such as `httpx.MockTransport`.

## 1. Read code as a sequence of decisions

A function rarely tells the whole story. A user-visible behaviour may cross public wrappers, configuration merging, data models, orchestration, transport interfaces and exception paths. Reading only the function with the most familiar name produces false confidence.

Tracing reconstructs the route taken for one specific input. It differs from architecture mapping: architecture is a relatively stable structural model, while a trace is one concrete journey through that structure under particular conditions.

Choose one small, deterministic HTTPX behaviour. Prefer a test that uses a mock or in-process transport so the trace does not depend on external network access, credentials or remote server availability. Find the test first, then follow the production symbols it exercises.

At the curriculum snapshot on **2026-12-28** (commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20`), a good candidate is:

```text
tests/client/test_redirects.py::test_redirect_301
```

That test constructs a `Client` with `httpx.MockTransport(redirects)`, calls `client.post("https://example.org/redirect_301", follow_redirects=True)` and asserts the final status, URL and one-entry redirect history. It is narrow, deterministic and exercises real client logic without sockets.

## 2. A trace table

Record each meaningful step in order. Replace generic labels with actual symbols from your checkout.

| Step | File and symbol | Input or state | Action | Output or next call | Evidence |
| ---: | --- | --- | --- | --- | --- |
| 1 | `Client.post()` in `httpx/_client.py` | URL string, POST, client defaults | Delegates to `Client.request()` | Request method and URL | Source call site |
| 2 | `Client.request()` | Arguments and client config | Calls `build_request()` | `Request` instance | Static read |
| 3 | `Client.build_request()` | URL, params, headers, timeout | Merges client config and constructs `Request` | `Request` with extensions | Static read / debugger |
| 4 | `Client.send()` | `Request`, `follow_redirects` | Checks state, applies timeout/auth setup | Enters redirect handling | Source |
| 5 | `_send_single_request()` | Current `Request` | Selects transport and calls `handle_request()` | Raw `Response` | Runtime probe |
| 6 | `MockTransport.handle_request()` and test handler `redirects()` | Request for `/redirect_301` | Returns `301` with `Location` | Redirect response | Test output |
| 7 | `_send_handling_redirects()` | Response with redirect location | Builds next request and appends history | Second request | Source / debugger |
| 8 | `MockTransport.handle_request()` | Redirected request to `/` | Returns `200` HTML | Final response | Test assertions |

Include branches only when they matter to the chosen behaviour. Here the important branch is `follow_redirects=True`; trace the non-following path later only if a question requires it. A trace should be reproducible: record the test node ID, exact command, Python version and repository SHA.

## 3. Use tools deliberately

Start with static navigation: “Find references”, “Go to definition”, symbol search and reading callers. Then run the narrowest relevant test. If the test is too broad, inspect its fixtures and reduce the question.

Example focused commands from the repository root with the contributor environment active:

```bash
python -m pytest tests/client/test_redirects.py::test_redirect_301 -q
```

If the project wrapper is required on your platform, run it with the same node ID after reading `docs/contributing.md` and `scripts/test`:

```bash
scripts/test tests/client/test_redirects.py::test_redirect_301
```

To observe the handler being called without editing the upstream test, run a small standalone probe in `investigation/evidence/`:

```python
import httpx


def redirects(request: httpx.Request) -> httpx.Response:
    print(f"handler saw: {request.method} {request.url}")
    if request.url.path == "/redirect_301":
        return httpx.Response(301, headers={"location": "https://example.org/"})
    return httpx.Response(200, html="<html><body>Hello, world!</body></html>")


with httpx.Client(transport=httpx.MockTransport(redirects)) as client:
    response = client.post(
        "https://example.org/redirect_301",
        follow_redirects=True,
    )

print("final:", response.status_code, response.url)
print("history:", [item.status_code for item in response.history])
```

Expected observations: the handler prints twice, once for the `POST /redirect_301` and once for the redirected `GET /`; final status is `200`, final URL is `https://example.org/`, and history is `[301]`. The second method change reflects HTTPX's redirect semantics, not a mistake in the trace.

Use a debugger when static reading cannot reveal values or branch selection:

1. Identify the test and production function.
2. Set a breakpoint at the boundary where behaviour becomes unclear, such as `_send_single_request()` after `transport = ...` or inside the mock handler.
3. Run only that test.
4. Inspect arguments, local variables and relevant attributes.
5. Step into one collaborator at a time.
6. Record the observed path, then remove the breakpoint and confirm `git status` is clean.

Do not step through every line merely because the debugger allows it. Before each pause, ask a concrete question: “Which value determines this branch?” or “What object crosses this interface?” Temporary logging or a `print()` in a local probe can help, but do not leave diagnostic noise in upstream files. Never log authorization headers, cookies or sensitive payloads.

## 4. Tests as executable narratives

Tests show how maintainers expect features to behave. Read setup, action and assertion separately. Fixtures may hide important setup; follow them when necessary. In `test_redirect_301`, the test itself supplies the custom `MockTransport`, while the shared `tests/conftest.py` still affects collection through autouse fixtures and environment cleanup. Understand only what your trace needs.

Do not assume a test proves more than it asserts. The test checks final status, final URL and history length; it does not prove every redirect status code, method rewrite edge case, header rule or credential-stripping behaviour. Those have separate tests and handlers in the same file. Write down the exact assertions and the scope they cover.

Trace the assertion back to your path: `len(response.history) == 1` is explained by `_send_handling_redirects()` appending the first response before following the redirect. If you claim that line caused the assertion, cite the source or observe the state in a debugger.

## 5. Common mistakes and debugging

- **Tracing by filename.** A file named `test_redirects.py` contains many cases. Start from one test node ID and its exact assertions.
- **Calling static guesses “observed”.** A function definition is evidence of possibility, not proof that your run reached it. Mark runtime-unverified hops as inferred.
- **Tracing the wrong branch.** Note relevant config defaults. `httpx.post()` and `Client()` default to `follow_redirects=False`; the test passes `follow_redirects=True` explicitly. Omitting that difference produces a different trace.
- **Assuming every stack frame is cause.** A stack trace records active calls at failure time; the first invalid state may have happened earlier.
- **Editing upstream source for diagnostics.** Use breakpoints or a local probe script. If you temporarily modify source, remove the change and verify the diff.
- **Ignoring environment setup failures.** If pytest cannot import `trustme`, `uvicorn` or another development dependency from `tests/conftest.py`, that is a setup problem. Follow the contributor setup; do not label it a redirect defect.

**Debugging challenge:** place a temporary breakpoint or diagnostic print inside a local copy of the flow at the boundary between `Client` and `MockTransport`. Demonstrate that your chosen test or probe reaches it, record the request method and URL at each hit, then remove the diagnostic change and confirm `git status --short` is clean.

**Checkpoint:** explain why a stack trace shows one failure path but does not automatically explain the root cause. Use a concrete example from your trace.

## 6. Practical task: produce a reproducible execution trace

Work in your clone and `investigation/` workspace. Do not modify upstream repository files in the final state.

### Step 1 — Pick and pin the behaviour

Choose one test that uses `MockTransport`, preferably `tests/client/test_redirects.py::test_redirect_301`. Record the repository URL, commit SHA, date, Python version and exact test node ID in `investigation/execution-trace.md` and `investigation/commands-run.md`.

### Step 2 — Run the test and capture the baseline

Activate the contributor environment created on Day 1's setup path (or your own verified environment). Run the focused test command and capture the result. If setup is incomplete, record the exact blocker and complete the documented installation before tracing.

### Step 3 — Trace from test to result

Using editor navigation, source reads and one runtime observation (debugger, temporary breakpoint or probe script), complete a trace table with at least six meaningful steps. For each step include:

- file and symbol;
- input or state;
- decision or transformation;
- output or next collaborator;
- evidence type (source, runtime observation or test assertion).

Include at least two inspected runtime values, such as the redirect location and `response.history`, or the request method/URL at both handler calls.

### Step 4 — Record what is not proven

Add a short “Scope and uncertainty” note. State which branches or behaviours your trace does not cover and label any hop you could not confirm at runtime.

### Step 5 — Clean up and review

Remove temporary diagnostics from tracked files. Run `git status --short` and `git diff --stat` inside the clone; confirm no unintended changes remain. Save any evidence under `investigation/evidence/`.

## Acceptance criteria

- [ ] The trace names one exact test node ID, command, commit SHA, date and Python version.
- [ ] At least six ordered steps connect the test input to the final assertion, including file and symbol names.
- [ ] At least two runtime values were actually observed and recorded, not guessed from names.
- [ ] At least one branch or redirect decision is explained with the value that drives it.
- [ ] Observed behaviour and inferred behaviour are clearly distinguished.
- [ ] Diagnostic changes were removed and `git status --short` shows no unintended tracked modifications.

## Deliverables

- `investigation/execution-trace.md` — trace table, runtime observations, scope and uncertainty note.
- `investigation/commands-run.md` — updated with exact test command, output and environment details.
- Optional `investigation/evidence/` probe script or trimmed terminal capture (no secrets).
- A written checkpoint answer about stack traces and root cause.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study codebase.
- [HTTPX tests](https://github.com/encode/httpx/tree/master/tests) — test layout and examples.
- [HTTPX redirect handling source](https://github.com/encode/httpx/blob/master/httpx/_client.py) — client orchestration and redirect logic.
- [HTTPX mock transport source](https://github.com/encode/httpx/blob/master/httpx/_transports/mock.py) — deterministic transport used by the test.
- [HTTPX redirects test](https://github.com/encode/httpx/blob/master/tests/client/test_redirects.py) — concrete test and handler used in this lesson.
- [HTTPX documentation](https://www.python-httpx.org/) — official user-facing behaviour.
- [HTTPX clients documentation](https://www.python-httpx.org/advanced/clients/) — request/config merging and lifecycle.
- [pytest documentation](https://docs.pytest.org/en/stable/) — node IDs, running focused tests and fixtures.
- [Python debugger documentation](https://docs.python.org/3/library/pdb.html) — built-in debugger commands and breakpoints.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — contributing practices.
- [Python debugging in VS Code](https://www.youtube.com/watch?v=COa-JHYuW3M) — optional video on using a visual debugger.
- [Stop using print(): learn the VS Code debugger](https://www.youtube.com/watch?v=XmpIBsnc3xU) — optional video on breakpoints, stepping and inspecting state.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- The completed trace table and runtime observation notes in `investigation/execution-trace.md`.
- The focused test command and result in `investigation/commands-run.md`.
- Optional probe script or trimmed capture under `investigation/evidence/`.
- Your checkpoint answer.

## Reflection

1. Which claimed call in your trace did you verify at runtime, and which did you only infer from source?
2. What value determined the most important branch you observed?
3. What would another learner need to reproduce your trace exactly?
