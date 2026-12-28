# Week 9, Day 2 — Reproduce the issue and define acceptance criteria

**Global day:** 58  
**Session target:** 90 minutes  
**Goal:** Turn a selected task into a reliable minimal reproduction, observable acceptance criteria and an evidence-backed description of the first divergence.

## Learning objectives

By the end of this session, you can:

- Distinguish a reproducible defect from an unverified report or expectation mismatch.
- Write a minimal reproduction script/test with pinned environment and baseline.
- Define acceptance criteria in `Given / When / Then` form using observable behaviour.
- Minimise variables while preserving the failure and identify the earliest divergence.
- Record non-reproduction honestly and ask maintainers a focused question instead of guessing.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study reproduction protocol, acceptance criteria and first-divergence tracing. |
| Exercise | 45 | Build and minimise a reproduction; write observable criteria and capture baseline output. |
| Review | 15 | Check reproducibility, redact sensitive data and complete the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Reproduction:** a minimal, repeatable procedure that demonstrates the observed behaviour under stated conditions.
- **Baseline:** the unmodified code state, commit SHA and environment against which the failure is observed.
- **Acceptance criterion:** an observable condition that must hold when the task is correctly resolved.
- **Expected behaviour:** result supported by documentation, API contract, existing test or maintainer statement.
- **Actual behaviour:** concrete observed result from running the reproduction.
- **Minimisation:** removing unrelated code, data and configuration while preserving the behaviour.
- **First divergence:** earliest point where observed state departs from expected state.
- **Diagnostic memo:** an honest record of attempted reproduction steps and blockers when the issue cannot be reproduced.
- **Determinism:** the same input under the same conditions produces the same observed result.

## 1. Reproduction before implementation

A fix without a reliable reproduction is guesswork. Before editing production code, prove that the current version exhibits the reported behaviour. If you cannot reproduce it, document the gap and ask a focused question. Do not quietly reinterpret the issue until it matches something you can fix.

Two tracks are valid for this week:

- **Real-candidate track:** use the issue/discussion you selected on Day 1 only if current status, policy and maintainer guidance support working on it. Base your branch on the current upstream default branch (or recorded PR base) and record the SHA.
- **Local simulation track:** if no suitable current issue is available, use a clearly labelled local project or helper that depends on HTTPX. Never report a deliberately introduced local bug as an HTTPX defect, and never open a public issue/PR for it.

The local simulation used across Days 2–7 is a tiny helper in `contribution/lab/redirect_helper.py` with a documented contract:

```python
# contribution/lab/redirect_helper.py — CONTROLLED LOCAL SIMULATION, NOT HTTPX SOURCE
from __future__ import annotations

import httpx


def fetch(
    url: str,
    *,
    follow_redirects: bool = True,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Response:
    """Fetch URL, following redirects by default as documented in README."""
    with httpx.Client(transport=transport) as client:
        return client.get(url)  # controlled defect: follow_redirects is ignored
```

Its documented contract says `follow_redirects=True` should follow redirects and `follow_redirects=False` should return the redirect response directly. That contract gives us an observable expected result; we will use it to practise reproduction, regression testing, a minimal fix and review without claiming an upstream bug.

## 2. Write a minimal reproduction

A good reproduction is small enough to understand quickly and contains only what is needed to trigger the behaviour. For the local lab, create `contribution/evidence/repro_redirect.py`:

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


transport = httpx.MockTransport(handler)
response = fetch(
    "https://example.test/start",
    follow_redirects=True,
    transport=transport,
)
print("status:", response.status_code)
print("url:", response.url)
print("history:", [r.status_code for r in response.history])
print("body:", response.text)
```

Run it as a module from the workspace root that contains `contribution/` (add empty `__init__.py` files to `contribution/` and `contribution/lab/` if your tooling requires regular packages):

```powershell
.\venv\Scripts\python.exe -m contribution.evidence.repro_redirect
```

Expected according to the helper's documented contract: status `200`, URL `https://example.test/target`, history `[302]`, body `done`. Actual on the controlled baseline: status `302`, URL `https://example.test/start`, history `[]`. That mismatch is concrete reproduction evidence.

Record:

- repository/helper commit SHA or version;
- OS, Python version, HTTPX version and install source;
- exact command;
- expected output and its source (README/docstring/contract/docs);
- actual output;
- repeatability (for deterministic case: consistent across repeated runs).

For a real-candidate issue, use the project's existing fixtures or a standalone script. If a real network interaction is essential, document why, use a harmless test endpoint with no secrets, and prefer a local server or `MockTransport` when it preserves the behaviour.

## 3. Define expected behaviour with acceptance criteria

Translate the task into observable criteria. “Make redirects better” is not testable. Use a behaviour table:

| Given | When | Then | Evidence |
| --- | --- | --- | --- |
| A mock transport returns 302 from `/start` to `/target`, and `/target` returns 200 `done`. | `fetch("/start", follow_redirects=True)` runs. | Final status is 200, final URL ends `/target`, history contains the 302, body is `done`. | Helper README/docstring plus HTTPX quickstart redirect contract. |
| The same transport returns 302 from `/start` to `/target`. | `fetch("/start", follow_redirects=False)` runs. | Returned response is the 302 with URL `/start` and empty history. | Helper contract preserves opt-out flag. |
| Transport returns 404 `not found`. | `fetch("/missing", follow_redirects=True)` runs. | Response is 404 with body `not found`; helper does not silently convert status. | Helper contract and HTTPX response semantics. |

Each criterion must be supported by evidence. If the expected behaviour is ambiguous or conflicts with current documentation, stop and ask a focused question; do not invent requirements.

## 4. Reduce the reproduction and find the first divergence

Minimise systematically:

1. Remove application layers, databases, credentials and unrelated configuration.
2. Replace the remote server with a deterministic `MockTransport` handler or local test server.
3. If the issue involves redirects, record each handler invocation so you can see exactly how many requests arrive.
4. Change one variable at a time (flag, method, transport, status code) and record the effect.
5. Stop when the remaining program still shows the mismatch and no further line can be removed without losing it.

For the controlled helper, a probe with invocation logging shows the earliest divergence clearly:

```python
def handler(request: httpx.Request) -> httpx.Response:
    print("handler:", request.method, request.url.path)
    if request.url.path == "/start":
        return httpx.Response(302, headers={"Location": "/target"})
    return httpx.Response(200, text="done")
```

Expected two handler calls (`/start`, then `/target`); actual one call (`/start`). Tracing into the helper shows that `fetch(..., follow_redirects=True)` receives `True` but calls `client.get(url)` without forwarding the argument. HTTPX's `Client.get` defaults to `follow_redirects=USE_CLIENT_DEFAULT`, and a fresh client's default is `False`; therefore the wrapper's parameter is dropped before the request reaches HTTPX's redirect handling. You can verify this in your own local helper source and in HTTPX's `Client.get` signature/docs. This is the first divergence, not the final 302 response itself.

## 5. Common mistakes and debugging

- **Starting with a fix.** Reproduce and write acceptance criteria first.
- **Using production data or credentials.** Build a synthetic handler, fixture or local server. Redact any necessary log lines.
- **Hiding variables in a large script.** Remove unrelated code until the failure is small and repeatable.
- **Confusing a deliberate local bug with an upstream defect.** Label simulation track artefacts clearly in filenames, memo and PR draft.
- **Inventing expected behaviour.** Cite docs, tests, docstring/README or maintainer statement; if unclear, ask.
- **Not recording versions or base SHA.** A reproduction that cannot be tied to a snapshot is hard to trust.
- **Assuming one run proves determinism for flaky issues.** Repeat and record frequency; isolate concurrency/network variables.
- **Fixing the symptom in the reproduction.** Do not modify the helper or add workarounds before the reproduction baseline is captured.

**Debugging challenge:** alter one variable in your reproduction and show that the result changes. For the local lab, set `follow_redirects=False` and observe that the 302/empty-history result is now *expected*, which proves the parameter controls the difference rather than the handler being broken. For a real issue, toggle the single configuration or input most plausibly causal and explain the evidence.

**Checkpoint:** what should you do when an issue's expected behaviour conflicts with current documentation? Answer in terms of evidence, uncertainty and a focused maintainer question.

## 6. Practical task: build the reproduction bundle

### Step 1 — Confirm the task and baseline

Record the issue/discussion URL and current status (real track) or declare the controlled local simulation (simulation track). Record the base commit SHA of the target repository or lab, date, OS, Python and HTTPX versions. Ensure the working tree is clean except for clearly untracked lab/evidence files.

### Step 2 — Write the minimal reproduction

Create `contribution/evidence/repro_redirect.py` for the lab or an equivalent script/test for the real candidate. It must run from documented setup instructions, use deterministic inputs where possible, and produce a short, clear output showing expected versus actual.

### Step 3 — Capture the baseline run

Run against unmodified code. Save the exact command and output in `contribution/reproduction.md` and `contribution/evidence/`. Do not fix anything yet. If reproduction fails, try a small number of documented variations and record each; then write a diagnostic memo with the blocker and a focused question.

### Step 4 — Write observable acceptance criteria

Add the `Given / When / Then` table to `contribution/reproduction.md`. Include only normal, boundary and failure cases relevant to the contract. Cite the evidence source for each expected result.

### Step 5 — Locate the first divergence

Using source reading and one runtime observation (handler logs, breakpoint or debugger), record the first point where observed state differs from expected. State clearly what is observed versus inferred and what remains to check.

### Step 6 — Freeze the baseline

Save the baseline output excerpt under `contribution/evidence/baseline-output.txt`. You will compare against this after implementing the fix later in the week.

## Acceptance criteria

- [ ] A minimal reproduction script/test exists and can be rerun from the documented environment.
- [ ] The memo records target/base SHA (or lab version), OS, Python/HTTPX versions, date and exact command.
- [ ] Expected behaviour cites a concrete source; actual behaviour records concrete status/output/history/exception.
- [ ] At least one `Given / When / Then` criterion is observable, relevant and supported by evidence.
- [ ] One-variable experiment demonstrates causal relevance rather than coincidence.
- [ ] The first divergence is recorded with source/runtime evidence, labelled observed vs inferred.
- [ ] If non-reproduction occurs, exact attempts and a focused question are documented instead of invented certainty.
- [ ] No secrets or personal data are stored; simulation artefacts are clearly labelled.

## Deliverables

- `contribution/reproduction.md` — context, environment, setup, minimal input/action, expected/actual, repeatability, acceptance criteria, first divergence and questions.
- `contribution/evidence/repro_redirect.py` (or real-candidate reproduction) and saved baseline output.
- Updated command log with exact commands and results.
- Checkpoint answer about conflicting documentation.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — minimal examples and required report context.
- [HTTPX quickstart](https://www.python-httpx.org/quickstart/) — redirects, response and client usage evidence.
- [HTTPX clients documentation](https://www.python-httpx.org/advanced/clients/) — client defaults and per-request overrides.
- [HTTPX redirect tests](https://github.com/encode/httpx/blob/master/tests/client/test_redirects.py) — deterministic mock-transport examples.
- [HTTPX documentation](https://www.python-httpx.org/) — official API contracts.
- [Git documentation](https://git-scm.com/docs) — status, revision and diff inspection.
- [pytest documentation](https://docs.pytest.org/en/stable/) — implementing reproduction as a focused test.
- [GitHub: About issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues) — issue discussion and reporting mechanics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — communication and contribution practice.
- [Complete Guide to Open Source - How to Contribute](https://www.youtube.com/watch?v=yzeVMecydCE) — optional video overview.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- `contribution/reproduction.md`.
- Reproduction script and saved baseline output under `contribution/evidence/`.
- Exact commands and environment details.
- Checkpoint answer.

## Reflection

1. What did you remove during minimisation, and did the behaviour stay the same?
2. Which acceptance criterion most directly captures the user-visible defect?
3. What evidence changed your confidence about the first divergence?
