# Week 8, Day 6 — Debugging and issue reproduction: turn a symptom into evidence

**Global day:** 55  
**Session target:** 90 minutes  
**Goal:** Investigate a real or controlled failure using a minimal reproduction, environment record, expected-versus-actual comparison and source trace, without overstating what is known.

## Learning objectives

By the end of this session, you can:

- Turn a vague symptom into a falsifiable problem statement with expected and actual behaviour.
- Build a minimal, deterministic reproduction and record the environment and exact commands.
- Use logging, breakpoints and controlled experiments to locate the earliest divergence.
- Distinguish a library defect from an expectation mismatch or environment failure.
- Redact secrets and limit the blast radius of debugging experiments.
- Write a concise debugging memo with evidence, confidence and open questions.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study the reproduction protocol, expected/actual evidence and debugging tools. |
| Exercise | 45 | Build and diagnose the controlled reproduction; capture environment and source evidence. |
| Review | 15 | Complete the debugging memo, checkpoint and acceptance checklist. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Symptom:** the observable surprising result, error or missing effect.
- **Falsifiable statement:** a precise claim that can be tested and shown wrong, e.g. “Given X under Y, Z returns A but contract E requires B.”
- **Minimal reproduction:** the smallest self-contained program or test that still demonstrates the behaviour.
- **Expected behaviour:** the result supported by docs, tests, API contract, maintainer statement or explicit requirement — not merely personal preference.
- **Actual behaviour:** what your run produced, including status, output, exception type/message and relevant state.
- **Earliest divergence:** the first point where observed state differs from the expected state.
- **Environment problem:** a failure caused by interpreter, dependency, port, proxy, filesystem or configuration rather than the code under investigation.
- **Controlled lab:** an exercise with a deliberately local or simulated failure, clearly not claimed to be an upstream defect.
- **Redaction:** removing or replacing secrets and personal data before saving/sharing logs.

## 1. A bug report is a technical experiment

“HTTPX is broken” is not a useful report. A good report lets another person reproduce the same behaviour under stated conditions and separates what happened from what you think caused it. Your first task is to reduce uncertainty, not to propose a patch.

Write the problem as a falsifiable statement:

> Given input X under environment Y, operation Z produces actual result A, while documented or expected result E is required by source S.

Include a minimal script or test, exact command, versions, traceback and the evidence for E. For HTTPX, the expected behaviour might come from the official docs, an existing test, an API docstring, the type/contract or a clearly stated user requirement. Do not call something a bug just because you expected a different default.

A useful issue-style structure (for a real issue only after checking project policy) is:

```text
Title: [concise behaviour summary]
Environment: OS, Python version, HTTPX version, relevant extras
Reproduction: smallest script/test and exact command
Expected: observable result, plus source of expectation
Actual: observed result and short traceback
Repeatability: always / intermittent (n/m attempts)
Evidence: relevant source path/symbol and what you ruled out
```

## 2. Expected and actual behaviour

At the checked HTTPX snapshot, several documented behaviours are easy to confuse if you do not check evidence:

- Top-level `httpx.get()` and a fresh `httpx.Client()` have `follow_redirects=False` unless you enable it; `Client.get(..., follow_redirects=...)` can override per call, and a client constructed with `follow_redirects=True` changes the default for its requests.
- `response.raise_for_status()` raises `httpx.HTTPStatusError` for 4xx/5xx responses and returns the response for successful statuses.
- Exceptions such as `httpx.ConnectError`, `httpx.ReadTimeout` and `httpx.HTTPStatusError` represent different failure layers; check the docs and exception classes rather than flattening every failure into “request failed”.

For HTTPX, compare across relevant dimensions only when a hypothesis requires it: sync versus async client, request method, transport, HTTP version, redirect configuration, timeout settings or streaming. Do not build a giant matrix without a question.

## 3. Reproduction protocol

1. Record repository commit SHA, Python version, HTTPX version/extras, OS and local environment.
2. Write the shortest script or test that shows the behaviour. Prefer `MockTransport` or a local test server over real external services.
3. State expected result and cite the source of that expectation.
4. Run it more than once if nondeterminism is suspected; record frequency.
5. Change one variable at a time.
6. Trace the relevant source path and identify the earliest point where observed state diverges from expectation.
7. Preserve trimmed logs while redacting secrets and personal data.

A compact standalone probe is often better than a large application:

```python
import httpx


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/start":
        return httpx.Response(302, headers={"Location": "/target"})
    if request.url.path == "/target":
        return httpx.Response(200, text="done")
    return httpx.Response(404, text="not found")


with httpx.Client(
    transport=httpx.MockTransport(handler),
    follow_redirects=True,
) as client:
    response = client.get("https://example.test/start")

print("status:", response.status_code)
print("url:", response.url)
print("history:", [r.status_code for r in response.history])
print("body:", response.text)
```

With HTTPX `0.29.0`, this prints status `200`, URL `https://example.test/target`, history `[302]` and body `done`. If your output differs, that is a concrete divergence to investigate.

## 4. Use debugging tools without contaminating evidence

Start with a minimal reproduction and static search of the call path. Add one diagnostic at a time:

- **Logging:** configure Python `logging` for the `httpx` logger at DEBUG when you need request/response flow. Do not log authorization headers, cookies or private payloads in shared output; prefer a local probe where possible.
- **Breakpoints:** use `breakpoint()` under `pdb` or an IDE breakpoint inside your local probe or focused test. Inspect arguments and state at a suspected boundary, then remove the breakpoint.
- **Controlled variable changes:** flip one setting (for example, `follow_redirects`, a timeout or a handler response) and observe the effect. Explain why the result changes causally.
- **Diff discipline:** run `git status --short` and `git diff` before and after; remove temporary diagnostics; do not commit `.env` files, logs with secrets or generated caches.

If you use a debugger, ask a question before every step: “Is the request built correctly here?”, “Which branch is selected?”, “What value enters the transport?” Avoid stepping through entire libraries without a hypothesis.

## 5. Distinguish defect from expectation mismatch or environment problem

Three different situations can look the same at first:

| Situation | Example | Evidence that distinguishes it |
| --- | --- | --- |
| Expectation mismatch | A fresh client does not follow a 302 because `follow_redirects` defaults to false. | Docs and default signature support the observed behaviour; enabling the flag changes the outcome. |
| Controlled local defect | Your helper accepts a `follow_redirects` option but forgets to pass it to `client.get`. | The handler is correct; the request stops at the 302; the helper's call path shows the missing value. |
| Environment failure | Connecting to a closed local port raises a connection error, or tests fail because dev dependencies are missing. | Exception type/traceback and environment record point to setup/connectivity, not the code path under test. |

A port conflict, missing optional dependency, unsupported Python version or proxy configuration can look like a library defect. Check the environment before blaming the code. Conversely, do not dismiss a reproducible failure as “user setup” without evidence. Compare against supported versions and the project's documented setup.

Do not test against production credentials or private services. Use mock transports or local servers where possible. Never paste tokens, cookies, authorization headers or private URLs into a public issue.

## 6. Common mistakes and debugging

- **Starting with a fix.** Reproduce and state expected/actual first; a patch without a reliable reproduction is guesswork.
- **Changing many variables at once.** You lose causal information. Change one variable and keep a log.
- **Treating your first guess as root cause.** Follow the call path to the first divergence and cite evidence.
- **Blaming HTTPX for a local wrapper/default mismatch.** Check the exact API defaults and your own code before calling something a defect.
- **Publishing sensitive logs.** Redact tokens, cookies, private hostnames and personal data; share only the relevant lines.
- **Reporting a controlled lab as an upstream bug.** Clearly label simulated failures. If you want to raise a real issue, first verify current status, reproduction and the project's contribution guide (which asks contributors to start with a discussion for many potential bugs/features).
- **Leaving diagnostics behind.** Remove print statements, breakpoints and temporary files before finishing.

**Debugging challenge:** create a local wrapper in `investigation/evidence/redirect_bug.py` that accepts `follow_redirects: bool` but accidentally calls `client.get(url)` on a client constructed with `follow_redirects=False`, ignoring the argument. Run it with `follow_redirects=True`, observe the returned 302, and trace the earliest divergence to the wrapper's call. Fix the local wrapper to pass the flag (or configure the client correctly), rerun, and record the before/after evidence. Label it clearly as a controlled local defect, not an HTTPX bug.

**Checkpoint:** what evidence would make you confident enough to ask maintainers whether a behaviour is a bug? Include expected-behaviour source, minimal reproduction, environment, actual result and what you ruled out.

## 7. Practical task: investigate and document a failure

### Step 1 — Choose the lab safely

Use the controlled local wrapper above, or a current open HTTPX issue only if you have verified it is still open, not already fixed, and appropriate under the current contribution guide. If using an external issue, record its URL and status fetched today. If no suitable issue exists, use the controlled lab and label it as such.

### Step 2 — Record the environment and baseline

In `investigation/bug-investigation.md`, record date, repository URL, commit SHA, Python version, HTTPX version and how it was installed. Include the exact failing command and full short output.

### Step 3 — State expected vs actual with evidence

Write the falsifiable statement. Cite at least one source for expected behaviour: official docs, a test, a docstring or a clear requirement. For the controlled wrapper, the expected behaviour comes from the wrapper's documented parameter contract and HTTPX's documented redirect option. Record actual status/body/history and the exception or missing effect.

### Step 4 — Trace the earliest divergence

Use source reading and one runtime observation (breakpoint/log/probe) to locate the earliest point where actual state differs from expected. Record file/symbol and observed value. Distinguish:
- confirmed source facts;
- runtime observations;
- hypotheses still unverified.

### Step 5 — Run one controlled variation and clean up

Change one variable (for example, `follow_redirects`, handler location or wrapper call) and record how the result changes and why that supports your causal explanation. Then run `git status --short` and confirm no tracked diagnostics or secrets remain.

## Acceptance criteria

- [ ] A minimal reproduction script/test and exact command exist and are safe to share.
- [ ] Environment details include OS, Python/HTTPX versions, repository commit SHA and date.
- [ ] Expected behaviour cites an evidence source and actual behaviour records concrete output.
- [ ] The report identifies the earliest observed divergence with source/runtime evidence.
- [ ] A controlled one-variable experiment supports the causal explanation.
- [ ] Known facts, hypotheses and unresolved questions are separated; no live upstream defect is claimed without verification.
- [ ] No secrets or personal data appear; no unintended tracked diagnostics remain.

## Deliverables

- `investigation/bug-investigation.md` — problem statement, environment, reproduction, expected/actual, source trace, experiment, confidence and open questions.
- `investigation/evidence/` — minimal reproduction script (for example `redirect_bug.py`), trimmed output and redacted debug notes.
- Updated `investigation/commands-run.md` — exact commands and results.
- A written checkpoint answer about the threshold for asking maintainers.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — issue/discussion expectations, OS/Python/dependency details and minimal examples.
- [HTTPX documentation](https://www.python-httpx.org/) — official behaviour and API contracts.
- [HTTPX quickstart](https://www.python-httpx.org/quickstart/) — redirects, responses and client usage examples.
- [HTTPX exceptions documentation](https://www.python-httpx.org/exceptions/) — exception classes and when they occur.
- [HTTPX clients documentation](https://www.python-httpx.org/advanced/clients/) — client defaults, configuration merging and lifecycle.
- [HTTPX redirect tests](https://github.com/encode/httpx/blob/master/tests/client/test_redirects.py) — executable expectations for redirect behaviour.
- [Python logging documentation](https://docs.python.org/3/library/logging.html) — loggers, handlers and levels.
- [Python debugger documentation](https://docs.python.org/3/library/pdb.html) — breakpoints and stepping.
- [HTTPX issues](https://github.com/encode/httpx/issues) and [discussions](https://github.com/encode/httpx/discussions) — check current status, never assume an issue is available.
- [Python debugging in VS Code](https://www.youtube.com/watch?v=COa-JHYuW3M) — optional video on visual debugging.
- [Complete Guide to Open Source - How to Contribute](https://www.youtube.com/watch?v=yzeVMecydCE) — optional video on responsible contribution workflow.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- `investigation/bug-investigation.md`.
- Minimal reproduction and redacted output under `investigation/evidence/`.
- Updated `investigation/commands-run.md`.
- Checkpoint answer.

## Reflection

1. What was the earliest divergence, and how did you prove it rather than guess it?
2. Which alternative explanation did you rule out, and with what evidence?
3. What single next experiment would most reduce the remaining uncertainty?
