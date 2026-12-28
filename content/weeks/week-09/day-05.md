# Week 9, Day 5 — Validation and self-review: think like a maintainer

**Global day:** 61  
**Session target:** 90 minutes  
**Goal:** Validate the patch at multiple levels, inspect the complete diff for risk and unintended changes, and produce an honest evidence table plus maintainer-style self-review.

## Learning objectives

By the end of this session, you can:

- Choose the right layered checks for a change and run them in an efficient order.
- Record commands and outcomes accurately, distinguishing pass, fail, skipped and blocked.
- Inspect the complete diff as a separate review task rather than rereading your intent.
- Evaluate correctness, test quality, compatibility, security, readability and scope.
- Identify residual risks and decide whether the patch needs revision before PR preparation.
- Separate test evidence, static-analysis evidence and reviewer judgement.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study validation layers, diff-review questions and risk assessment. |
| Exercise | 45 | Run checks, inspect the full diff and write the validation/review record. |
| Review | 15 | Fix review findings, rerun affected checks and answer the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Validation table:** structured record of each check, exact command, result and evidence/note.
- **Focused check:** the new regression test or single relevant test node.
- **Related suite:** tests around the changed module or behaviour.
- **Broader checks:** full project test suite or larger documented gate, including lint/type/docs checks.
- **Static analysis:** linting, formatting check, type checking and similar tools that inspect code without running all scenarios.
- **Self-review:** reading the complete diff as though you were an unfamiliar maintainer.
- **Residual risk:** a remaining uncertainty or limitation that tests do not eliminate.
- **Pre-existing failure:** a failure present on the base revision unrelated to the change; prove it with baseline evidence.
- **Skipped/blocked:** check not executed due to platform, environment, missing service or policy; must be labelled honestly.

## 1. A passing regression test is the beginning

A patch can pass its new test and still break a neighbour. Validation should be layered:

1. **Regression test** — prove the specific defect is fixed.
2. **Original reproduction** — confirm the user-visible behaviour matches Day 2 criteria.
3. **Related tests** — run the module/area around the change.
4. **Broader project checks** — follow documented commands for tests, lint, formatting, typing and docs where applicable.
5. **Diff review** — inspect every changed line for scope, compatibility and accidental artifacts.

For HTTPX at the curriculum snapshot, `docs/contributing.md` documents `scripts/test`, `scripts/check` and `scripts/lint`, and notes ports 8000/8001 for the test suite. The exact commands and workflow matter; read them from your checkout. On Windows without a POSIX shell, use a compatible shell or equivalent tools from your isolated environment as recorded on Day 4, and state any deviation. Do not report a check as passed if you could not run it.

For the local simulation, run from the workspace root:

```powershell
.\venv\Scripts\python.exe -m pytest contribution/lab/tests/test_redirect_helper.py -q
.\venv\Scripts\python.exe -m contribution.evidence.repro_redirect
```

If the lab has more than one test file, run the lab test folder as the related suite. For a real HTTPX change, start with exact node IDs from your regression test, then the relevant test file/module, then the documented broader test/check command if the environment supports it.

## 2. Review the diff as a separate task

First inspect the file list and stat, then read the complete diff hunk by hunk. Ask:

- Does every changed line support the issue and its acceptance criteria?
- Did generated files, caches, `.env`, local databases or editor settings enter the patch?
- Are public interfaces, defaults or exception behaviour changed? If so, is that required and documented?
- Are exceptions handled consistently with nearby code?
- Are tests deterministic, meaningful and linked to the contract?
- Are docs updated where users need them, or is no doc change needed?
- Did the patch accidentally expose secrets or personal data?
- Is the change compatible with the declared Python floor and platforms?
- Could a reviewer understand the change from the diff and short description?

Run helper commands such as:

```bash
git status --short
git diff --check
git diff --stat
git diff
```

For a staged change, also inspect `git diff --cached`. Reading your own diff slowly often catches unused imports, debug prints, duplicated logic, unintended whitespace or missing test assertions.

## 3. Quality checks and an honest evidence table

Use project tools rather than guessing style. Do not auto-format the entire repository unless the project expects it; a localized change should not create unrelated formatting churn. Type checking can reveal interface mismatches runtime tests miss, though it does not replace behavioural tests. Coverage can show whether a branch is exercised, but a coverage percentage is not proof of assertion quality.

Maintain a validation table:

| Layer | Check | Exact command | Result | Evidence / note |
| --- | --- | --- | --- | --- |
| Regression | New test | `python -m pytest ...::test_fetch_follows_redirect_when_requested -q` | pass/fail | Trimmed output saved. |
| Reproduction | Minimal probe | `python -m contribution.evidence.repro_redirect` | expected/unexpected | Output compared to baseline. |
| Related | Lab tests or module suite | documented command | pass/fail | Include counts. |
| Static | Format/type/lint | project script or equivalent | pass/fail/blocked | Exact reason if blocked. |
| Broader | Full suite / project check | documented command | pass/fail/skipped | Environment/ports/network notes. |
| Review | Full diff inspection | `git diff` | findings | Issues fixed or residual risk. |

Never write “all tests pass” if only the regression test ran. A skipped check is “skipped”, not green. If a failure looks pre-existing, reproduce it on the base commit or provide evidence that it is unrelated; do not assume.

## 4. Review risk and scope

Consider risks relevant to the change:

- **Behavioural compatibility:** could existing callers depend on the old behaviour? In the lab, the fix makes `follow_redirects=True` actually follow redirects as documented; callers using `False` still get the redirect response. For a real HTTPX change, consider default values, exception types, sync/async behaviour, streaming and resource cleanup.
- **Security:** redirects and auth headers can interact; never leak credentials across domains in examples. Redact logs and test data.
- **Performance/resource use:** new loops, retries, buffers or streams may change resource consumption.
- **Platform/Python compatibility:** avoid syntax/APIs above the declared minimum version; check optional extras if relevant.
- **Test coverage gaps:** identify which branches/edge cases are untested and why that is acceptable or needs a test.
- **Scope:** if the fix requires a broader design change, stop and discuss scope rather than silently expanding the patch.

A useful maintainer-style self-review format is:

```markdown
## Correctness
- Does the patch fix the reproduced cause? Evidence:

## Tests
- Regression test fails before and passes after? Companion cases?
- What remains untested?

## Compatibility / risk
- Public API, defaults, Python floor, sync/async, security, resources:

## Readability and scope
- Is the diff focused? Any unrelated changes or missing docs?

## Verdict
- Ready for PR preparation / Needs revision (list)
```

## 5. Common mistakes and debugging

- **Only running the new test.** Related behaviour can regress.
- **Overstating check results.** Record exact scope and honest skips/blocks.
- **Trusting auto-format blindly.** It can reformat unrelated files and hide logic changes in noise.
- **Ignoring baseline failures.** Prove whether a failure predates your fix.
- **Reviewing from memory instead of the diff.** Intent biases perception; read the actual lines.
- **Letting generated files into the patch.** Check `git status` and remove caches, logs, local environment files and screenshots not meant for the task.
- **Skipping risk notes.** A reviewer needs to know what you did not test or where behaviour could be subtle.
- **Treating coverage as correctness.** A line can run without a meaningful assertion.

**Debugging challenge:** introduce an unrelated whitespace change (or an accidental generated file) into your workspace, run the checks, then catch it during diff review and remove it. Explain why reviewing the complete diff matters even when all tests pass. Record the finding and cleanup in `contribution/review.md`.

**Checkpoint:** what is the difference between test evidence, static-analysis evidence and reviewer judgement? Give one concrete example of each from your validation work.

## 6. Practical task: validate and self-review the patch

### Step 1 — Run the layered checks

Run the regression test, original reproduction, related tests and any applicable broader/static checks from the project guide. Capture exact commands and trimmed outputs. Record all results in `contribution/test-evidence.md` using the validation table. For any check not run, state why.

### Step 2 — Inspect the full diff

Run `git status --short`, `git diff --check`, `git diff --stat` and full `git diff` (including cached if staged). Read every hunk. Look specifically for debug leftovers, unused imports, unrelated formatting, accidental secrets, missing assertions and incomplete docs.

### Step 3 — Write maintainer-style self-review

Create `contribution/review.md` with the four sections: Correctness, Tests, Compatibility/risk, Readability/scope, plus a clear verdict. Cite source paths, diff hunks and test evidence. List residual risks and questions for a reviewer.

### Step 4 — Fix findings and rerun affected checks

Address issues you discover. If you change code or tests, rerun the affected checks and update the validation table and evidence. If a finding is intentionally out of scope, explain why in the review.

### Step 5 — Freeze the validated patch

Confirm the final diff matches the evidence being reported. Save `git diff` output under `contribution/evidence/final.diff` (or a redacted equivalent). Do not claim a check passed after changing code unless you reran it.

## Acceptance criteria

- [ ] The validation table records regression, reproduction, related and applicable broader/static checks with exact commands and honest outcomes.
- [ ] Every failed, skipped or blocked check is labelled and explained; pre-existing failures are supported by baseline evidence if claimed.
- [ ] The complete diff was inspected for unrelated changes, generated artifacts, secrets and missing tests/docs.
- [ ] The maintainer-style review addresses correctness, tests, compatibility/risk, readability and scope.
- [ ] Findings are fixed or explicitly explained; affected checks were rerun after changes.
- [ ] Residual risks and untested cases are stated clearly.
- [ ] The final captured diff corresponds to the validated patch.

## Deliverables

- `contribution/test-evidence.md` — layered validation table and trimmed command outputs.
- `contribution/review.md` — maintainer-style self-review with verdict.
- `contribution/evidence/final.diff` and any check output excerpts.
- Updated `contribution/change-summary.md` if implementation notes changed.
- Checkpoint answer distinguishing test, static and reviewer evidence.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — test/check/lint commands, ports and coverage expectation.
- [HTTPX project metadata](https://github.com/encode/httpx/blob/master/pyproject.toml) — ruff, mypy, pytest, warnings and coverage configuration.
- [HTTPX CI workflows](https://github.com/encode/httpx/tree/master/.github/workflows) — what maintainers run automatically.
- [HTTPX tests tree](https://github.com/encode/httpx/tree/master/tests) — related suites and fixtures.
- [HTTPX documentation](https://www.python-httpx.org/) — expected contracts for manual verification.
- [Ruff documentation](https://docs.astral.sh/ruff/) — linting and formatting checks.
- [Coverage.py documentation](https://coverage.readthedocs.io/en/latest/) — interpreting coverage output without confusing it with correctness.
- [Git diff documentation](https://git-scm.com/docs/git-diff) — reviewing working tree, staged and commit diffs.
- [pytest documentation](https://docs.pytest.org/en/stable/) — running focused and broader test selections.
- [GitHub: Reviewing changes](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests) — what reviewers inspect and how review conversations work.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — contributor communication and quality expectations.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- `contribution/test-evidence.md`, `contribution/review.md` and `contribution/evidence/final.diff`.
- Check output excerpts and notes on findings fixed.
- Checkpoint answer.

## Reflection

1. Which check caught something your regression test did not?
2. Which residual risk would you highlight first to a maintainer?
3. What did diff review reveal that reading your code from memory missed?
