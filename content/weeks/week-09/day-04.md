# Week 9, Day 4 — Make the smallest correct change

**Global day:** 60  
**Session target:** 90 minutes  
**Goal:** Use the reproduction and failing regression test to implement a focused, convention-aligned fix that addresses the root cause without unrelated refactoring.

## Learning objectives

By the end of this session, you can:

- Explain the causal chain from the first divergence to the defective behaviour before editing code.
- Choose the smallest change that satisfies the agreed contract, not merely the smallest diff.
- Follow nearby code style, typing, error-handling and dependency conventions.
- Keep compatibility, async/sync parity and optional-feature implications in view where relevant.
- Verify the causal fix by turning the regression test green while preserving existing behaviour.
- Produce a clear engineering note describing root cause, chosen approach and alternatives.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study root-cause reasoning, minimal-change discipline and compatibility checks. |
| Exercise | 45 | Implement the focused fix on a branch, run the new test and inspect the diff. |
| Review | 15 | Complete the engineering note, checkpoint and acceptance criteria. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Root cause:** the underlying reason the observed failure occurs, not just the location where the error surfaces.
- **Causal chain:** the sequence from the root cause to the user-visible symptom.
- **Minimal correct change:** the smallest coherent code change that satisfies the contract and preserves intended behaviour.
- **Scope creep:** unrelated cleanup, refactoring, formatting or dependency changes added to a task.
- **Compatibility:** preservation of supported Python versions, platforms, sync/async behaviour and public contracts.
- **Local convention:** the patterns used by nearby code and tests in the project.
- **Engineering note:** concise explanation of root cause, approach, alternatives, impact and evidence.
- **Diff hygiene:** keeping the patch limited to intentional source, test and documentation changes with no generated clutter.

## 1. Fix the cause, not the visible symptom

Once the regression test captures the defect, trace the root cause. The final exception or wrong response may occur far downstream from the mistake. Identify the first invalid state or missing decision, then explain the causal chain before changing code.

For the controlled local lab, Day 2 and Day 3 established:

1. The helper's documented contract says `follow_redirects=True` by default and callers can pass `False` to opt out.
2. `fetch()` receives the flag but calls `client.get(url)` without forwarding it.
3. A fresh `httpx.Client()` defaults to `follow_redirects=False`, and `Client.get()` uses the client default when no override is supplied.
4. Therefore the helper always returns the first redirect response, regardless of its own argument.

The final `302` is a symptom. The root cause is that `fetch()` drops its `follow_redirects` argument before calling the client. Fixing the HTTPX client globally would be absurd; the defect is in the helper's call.

A good contribution is usually the smallest change that satisfies the agreed behaviour. Small does not mean clever or cryptic; it means limited scope, clear intent and minimal risk. Avoid broad refactors, formatting entire files, renaming unrelated symbols or changing public APIs unless the task requires it and maintainers agree.

## 2. Follow local conventions and check compatibility

Read nearby code and recent changes. Match naming, typing style, error handling, docstring conventions and helper patterns. If the project uses an abstraction, use it rather than introducing a competing one. Do not add a dependency for a problem the standard library or existing utilities solve.

For HTTPX contributions at the curriculum snapshot:

- `pyproject.toml` declares `requires-python = ">=3.10"` and mypy `strict = true` for the package; tests have a slightly relaxed typing override.
- Ruff handles linting/formatting; contributor scripts are the source of truth.
- Client code aims to keep sync and async APIs aligned where behaviour is shared.
- Warning policy is configured as errors in pytest except explicit ignores.
- `docs/contributing.md` requires checking the current workflow and warns about local test ports.

For the local lab, the surrounding helper is typed and uses a `with httpx.Client(...)` context. The smallest aligned fix is:

```diff
--- a/contribution/lab/redirect_helper.py
+++ b/contribution/lab/redirect_helper.py
@@
     """Fetch URL, following redirects by default as documented in README."""
     with httpx.Client(transport=transport) as client:
-        return client.get(url)  # controlled defect: follow_redirects is ignored
+        return client.get(url, follow_redirects=follow_redirects)
```

This passes the flag explicitly at the call where policy is applied. An alternative is to construct the client with `httpx.Client(transport=transport, follow_redirects=follow_redirects)` and call `client.get(url)`. Both satisfy the contract for this one-request helper; forwarding on `get()` keeps the effective policy visible beside the request and mirrors the helper's per-call parameter. Choose one, explain why, and avoid changing both layers without reason.

For a real HTTPX candidate, the diff might touch a production module, a test file and possibly user documentation. Keep those changes directly tied to the issue. If the change alters a public contract, default, exception type or documented behaviour, pause and seek maintainer direction instead of silently deciding compatibility policy.

## 3. Keep the diff reviewable

Before and after the change, inspect `git status` and `git diff`. Keep generated files, local databases, `.env` files, caches and editor settings out of the patch unless explicitly required.

Useful workflow for the lab (initialise Git in your `contribution/` workspace only if it is not already tracked; do not commit inside the HTTPX clone for simulation work):

```bash
git status
git switch -c fix/follow-redirects-flag
git diff
# edit contribution/lab/redirect_helper.py
git diff --check
git diff --stat
git diff
```

For a real HTTPX branch, create the branch from the current base branch in your fork and keep your changes limited to the task. Do not reformat files with global auto-formatters unless the project expects it; `scripts/lint` or equivalent may touch more than intended if used carelessly.

A patch should make it obvious which lines implement the fix and which tests protect it. Comments should explain non-obvious reasoning, not narrate each line. Update documentation only if user-visible behaviour or usage instructions changed. In the lab, the docstring already states the contract; no doc change is needed unless implementation adds nuance. In a real project, check docs and changelog policy before editing them.

## 4. Verify the causal fix

Run the regression test first, then the related test set and project-prescribed checks. Confirm the original reproduction now behaves as expected. If the fix makes the test pass but breaks another case, revisit the root cause. Do not modify the test to hide a failure.

For the controlled lab:

```powershell
.\venv\Scripts\python.exe -m pytest contribution/lab/tests/test_redirect_helper.py -q
.\venv\Scripts\python.exe -m contribution.evidence.repro_redirect
```

After the one-line fix, both the follow-enabled and follow-disabled cases should pass, and the probe should print status `200`, URL `https://example.test/target`, history `[302]`, body `done`. Compare against `contribution/evidence/baseline-output.txt`; save the post-fix output as `contribution/evidence/after-fix-output.txt`.

For a real HTTPX change, run:

1. the new regression test by exact node ID;
2. the nearest related test module/file;
3. broader suites/checks prescribed by the contribution guide (for example focused `scripts/test`, `scripts/check` where available) — record honestly if a platform/environment prevents a check.

## 5. Common mistakes and debugging

- **Fixing where the symptom appears.** For the lab, returning a fake 200 from the helper instead of enabling redirects would hide the cause and break semantics. Trace the first divergence first.
- **Changing multiple layers.** Do not both configure the client default and pass per-call overrides unless needed; extra changes complicate review.
- **Sneaking in refactors.** Renaming parameters, reformatting unrelated code or upgrading dependencies creates scope creep.
- **Fixing the test instead of the code.** Weakening assertions to get green defeats the red/green evidence.
- **Breaking opt-out behaviour.** Always run companion tests such as `follow_redirects=False`; a fix that forces redirects would introduce a worse regression.
- **Ignoring compatibility.** Check Python version floor, typing rules, optional extras and sync/async parity in real projects.
- **Leaving generated or temporary files.** Run `git status` and `git diff --stat` before declaring the fix complete.

**Debugging challenge:** review your own patch and identify one plausible edge case it does not cover. For the lab, consider an invalid URL or a redirect loop; for a real issue, consider boundary/failure cases from Day 2. Either add a justified test/change if the contract requires it, or record why it is outside this issue's scope and should be handled separately.

**Checkpoint:** what made your fix the *smallest correct fix* rather than merely the *smallest code change*? Explain both scope and correctness.

## 6. Practical task: implement and explain the focused fix

### Step 1 — Confirm the baseline is red

Run the Day 3 regression test against the unmodified code and confirm the expected failure still matches `contribution/evidence/regression-red.txt`. Do not start editing until the failing behaviour is freshly verified.

### Step 2 — Create a focused branch

For the simulation track, use a local Git workspace for `contribution/` or record a before/after file diff if you are not using Git there. For the real-candidate track, create a branch from the correct upstream base in your fork and record its name in your notes. Never branch from an unrelated dirty state.

### Step 3 — Implement the root-cause fix

Make the smallest change that satisfies the acceptance criteria from Day 2. Follow nearby conventions, avoid unrelated edits and preserve public contracts. If you discover a broader design problem, stop and document the scope question instead of expanding the patch.

### Step 4 — Prove red → green

Run the exact regression test and the original reproduction. Save the post-fix output. Run a related test module or companion tests (for the lab, the opt-out test; for a real issue, nearby tests/documented checks). Record every command and result honestly, including any skipped or environment-blocked check.

### Step 5 — Inspect the diff

Run `git diff --check`, `git diff --stat` and the full diff. Confirm:

- only necessary files/lines changed;
- no secrets, local config, caches or generated files are included;
- test changes correspond to the regression contract;
- docs changed only if needed;
- comments explain non-obvious reasoning.

### Step 6 — Write the engineering note

Create `contribution/change-summary.md` with:

1. root cause and causal chain (with file/symbol evidence);
2. chosen approach and exact changed files;
3. at least one alternative considered and why rejected;
4. compatibility/scope impact;
5. test evidence (red baseline, green after fix, related tests);
6. remaining uncertainties or follow-ups (without claiming maintainer approval).

## Acceptance criteria

- [ ] The root cause and causal chain are explained with source/runtime evidence before the diff summary.
- [ ] The regression test changes from the expected red failure to green.
- [ ] The original reproduction now matches the expected behaviour.
- [ ] Companion/related tests pass or any failures are accurately recorded and analysed.
- [ ] The diff contains only necessary, convention-aligned changes with no unrelated refactoring or clutter.
- [ ] Compatibility/scope considerations are addressed (including opt-out paths where relevant).
- [ ] The engineering note records approach, alternatives, changed files and honest test evidence.
- [ ] No speculative or unrelated change remains; `git diff --check` is clean.

## Deliverables

- Focused implementation change (one-line lab fix or real-candidate patch on a branch).
- Updated `contribution/lab/tests/test_redirect_helper.py` / real-candidate regression test from Day 3.
- `contribution/change-summary.md` — root cause, approach, alternatives, compatibility and evidence.
- `contribution/evidence/after-fix-output.txt` and updated command/repair notes.
- Checkpoint answer and edge-case note.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — current workflow, test/check commands and policy.
- [HTTPX project metadata](https://github.com/encode/httpx/blob/master/pyproject.toml) — Python floor, dependencies, ruff and mypy settings.
- [HTTPX client source](https://github.com/encode/httpx/blob/master/httpx/_client.py) — request building, redirect handling and public method signatures.
- [HTTPX redirect tests](https://github.com/encode/httpx/blob/master/tests/client/test_redirects.py) — redirect/opt-out behaviour examples.
- [HTTPX documentation](https://www.python-httpx.org/) — user-facing contracts, including redirect defaults.
- [HTTPX quickstart](https://www.python-httpx.org/quickstart/) — redirect usage evidence.
- [pytest documentation](https://docs.pytest.org/en/stable/) — focused tests and assertions.
- [Git documentation](https://git-scm.com/docs) — branch, diff and status commands.
- [GitHub: Creating a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request) — upcoming Git/PR workflow context.
- [Git & GitHub Crash Course for Beginners](https://www.youtube.com/watch?v=mAFoROnOfHs) — optional video on branches and commits.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- The focused code change and diff/stat/check output.
- Updated regression test results and post-fix reproduction output.
- `contribution/change-summary.md`.
- Checkpoint and edge-case note.

## Reflection

1. How did you distinguish the root cause from the symptom?
2. Why did you choose this change over an alternative, and what did you deliberately leave unchanged?
3. What evidence convinced you the fix was correct without over-scoping it?
