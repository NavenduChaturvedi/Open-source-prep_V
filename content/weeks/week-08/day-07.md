# Week 8, Day 7 — Investigation dossier and contribution shortlist

**Global day:** 56  
**Session target:** 90 minutes  
**Goal:** Synthesize the week into a compact, verifiable codebase investigation dossier and evaluate realistic contribution opportunities without prematurely editing upstream code.

## Learning objectives

By the end of this session, you can:

- Assemble investigation evidence into an operational dossier rather than disconnected notes.
- Audit every major claim for a path, symbol, test, command or documentation source.
- Explain the repository's current contribution policy and scope accurately.
- Evaluate two or three candidate contribution areas with explicit uncertainty and reasons to defer.
- Perform a handoff test so another learner can reproduce setup and trace one behaviour.
- Identify the smallest safe next step for a candidate area without claiming approval.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study dossier standards, contribution evaluation and the handoff test. |
| Exercise | 30 | Assemble, cross-check and tighten the investigation dossier. |
| Review | 15 | Present a five-minute walkthrough, complete the checkpoint and check acceptance criteria. |
| Quiz assessment | 15 | Complete the Week 8 review quiz through the separate assessment activity. |

The four activities total 90 minutes and map to the `lesson`, `exercise`, `review` and `quiz` items in `week.json`; the quiz is completed through the separate Week 8 assessment after the dossier walkthrough.

## Key terminology

- **Dossier:** a compact, evidence-backed set of documents that lets a contributor re-enter a repository and continue investigating safely.
- **Operational document:** written to support action and verification, not to sound impressive.
- **Handoff test:** asking another person to reproduce one setup step or trace using only your dossier.
- **Candidate opportunity:** a possible contribution area supported by observed evidence, still subject to issue status, maintainer guidance and current policy.
- **Shortlist:** two or three candidates ranked by transparent criteria, each with uncertainties and a defer reason.
- **Scope boundary:** what a candidate change would deliberately not touch.
- **Maintainer alignment:** consistency with the project's current direction, contribution process and stated scope.
- **Evidence trail:** the paths, symbols, commands, outputs and snapshot identifiers supporting a claim.

## 1. Why synthesis matters

After six sessions of reading, tracing and testing, you should not have six disconnected folders of notes. A contributor needs a compact map that helps them return to the project later. The dossier is not a school essay; it is an operational document. It should answer:

- How do I get oriented again?
- How do I reproduce the setup and one test?
- How does the traced behaviour work, and what evidence supports it?
- What does the test suite cover and not cover?
- What did the debugging investigation establish?
- Where might a small, responsible next investigation begin?

The strongest dossier links claims to evidence: paths, symbols, test names, commands, commit SHA and official documentation. Avoid vague statements such as “the project is modular” unless you show the boundary and why it matters. Do not copy the README. Summarize only what helps a future contribution.

## 2. Required dossier structure

At the end of the week, `investigation/report.md` should integrate the following sections (the existing `investigation-report-template.md` provides a scaffold):

1. **Snapshot and project profile:** purpose, users, licence, supported Python range, repository URL, inspected commit SHA and date.
2. **Health and contribution policy:** release/commit activity, CI, issue/PR responsiveness, docs and maintenance evidence; limits of the assessment; current contribution process and any discussion-first or scope guidance.
3. **Local setup/environment:** exact commands, interpreter, dependency inputs, required ports/services and known deviations.
4. **Architecture map:** major components, responsibilities, dependency direction and one vertical slice.
5. **Execution trace:** exact test node ID/command, runtime path, observed values and assertions.
6. **Test map:** normal, error and edge/parametrized tests, fixtures, test doubles and coverage gaps.
7. **Debugging/reproduction investigation:** minimal reproduction, expected/actual, environment, source trace, experiment and unresolved questions.
8. **Contribution shortlist:** two or three candidate areas with rationale, difficulty, affected files/tests/docs, missing information and a reason to defer.

You may keep detailed evidence in the separate files (`architecture-map.md`, `execution-trace.md`, `environment.md`, `test-map.md`, `bug-investigation.md`, `contribution-hypothesis.md`) and link/summarize them from `report.md`. The report should stand alone as an orientation document.

Mechanically audit the workspace before handoff. This small check only confirms presence and a basic snapshot marker; it does not replace reading the evidence:

```python
from pathlib import Path

root = Path("investigation")
required = [
    "report.md",
    "architecture-map.md",
    "execution-trace.md",
    "environment.md",
    "test-map.md",
    "bug-investigation.md",
    "contribution-hypothesis.md",
    "commands-run.md",
]
missing = [name for name in required if not (root / name).exists()]
report = (root / "report.md").read_text(encoding="utf-8") if (root / "report.md").exists() else ""
print("Missing files:", missing or "none")
print("Has commit SHA marker:", "Commit SHA inspected:" in report)
print("Mentions open questions:", "open question" in report.lower())
```

Adapt the checks to your template, record the command/output in `commands-run.md`, and never treat automated presence checks as proof that a claim is true.

## 3. Evaluate contribution opportunities

A useful candidate opportunity has a clearly described problem, a verifiable behaviour or bounded documentation gap, understandable scope, a plausible test and alignment with current project direction. Avoid issues that require deep protocol expertise until you can explain the affected path. Avoid “I can rewrite this whole module” as a first contribution.

At the curriculum check, two primary-source facts about HTTPX matter for any shortlist:

- `docs/contributing.md` says contributions should generally start with a discussion; potential bugs may be raised as a “Potential Issue” discussion and feature requests as an “Ideas” discussion, after which maintainers decide whether to escalate to an issue or consider a pull request.
- `.github/PULL_REQUEST_TEMPLATE.md` states that HTTPX is in **low-level maintenance** and feature work is focused on `encode/hip`. Confirm current wording and maintainer comments when you investigate, because policy can change.

A candidate such as “add a large new feature” is therefore not automatically aligned. Documentation fixes, test improvements, focused bug reports with reproductions or small correctness fixes can be better candidates — but even these must be checked against current issue/discussion status and maintainer guidance.

Score each candidate from 1–3 for clarity, scope, testability, prerequisite knowledge and maintainer alignment. This score is a prioritization aid, not objective truth. Include one reason to defer each candidate. A mature contributor knows when not to start.

Example shortlist row:

| Candidate area | Evidence today | Clarity | Scope | Testability | Prerequisites | Alignment | Reason to defer / next step |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Documentation gap confirmed by running an example against current docs. | Link/line in `docs/` plus observed mismatch. | 3 | 3 | 2 | 3 | 3 | Check current contribution policy and whether a discussion or issue already covers it; smallest next step is a discussion draft, not an unannounced edit. |
| Small behaviour in traced client flow that looks inconsistent with a test/doc string. | Source path, test name, reproduction output. | 2 | 2 | 3 | 2 | 2 | Ask whether expected contract is intentional; confirm no existing issue/PR first. |
| Large protocol feature requiring new design across layers. | Architecture map shows many affected boundaries. | 1 | 1 | 2 | 1 | 1 | Defer until maintainers signal demand and scope; not a first contribution. |

The rows are illustrative patterns, not claims about live HTTPX issues. Replace them with your own evidence-backed candidates or explicitly conclude that none is suitable yet.

## 4. Peer handoff test

Give the dossier to someone who has not followed your investigation, or perform a self-handoff from a clean shell/new directory. Ask them to:

1. recreate or verify the environment using `environment.md`/`report.md`;
2. run one focused test;
3. locate the entry point and explain the selected vertical slice;
4. identify what is confirmed versus uncertain.

If they cannot do it, find the missing instruction or unsupported assumption. A dossier succeeds when it transfers understanding, not when it looks polished.

## 5. Common mistakes and debugging

- **Copying README prose.** Restate only what helps a contributor act; cite the README path for details.
- **Mixing facts, interpretations and wishes.** Label each: observed, inferred with confidence, or open question.
- **Presenting a shortlist candidate as approved work.** It is a hypothesis; maintainers may redirect you to a discussion or decline.
- **Ignoring current policy.** HTTPX's contribution guide and PR template can change; re-check them before any public action.
- **Hiding setup failures.** If full tests could not run because of ports, dependencies or platform, record the blocker and what did run.
- **Including secrets or oversized logs.** Trim logs and redact sensitive values.
- **Missing the snapshot SHA.** Without it, a reader cannot tell which source version your paths and observations describe.

**Debugging challenge:** ask a peer (or a fresh session) to follow your setup instructions from a clean clone/environment, stopping at the first ambiguous step. Record the exact ambiguity and improve the instruction. Do not rely on knowledge you gained earlier but did not write down.

**Checkpoint:** which part of your dossier would save the next contributor the most time, and how do you know? Support your answer with a handoff observation rather than opinion alone.

## 6. Practical capstone: assemble and present the dossier

### Step 1 — Audit the evidence files

Open each artefact created this week: `investigation/report.md`, `architecture-map.md`, `execution-trace.md`, `environment.md`, `test-map.md`, `bug-investigation.md`, `contribution-hypothesis.md` and `commands-run.md`. Check that each contains the snapshot (date, commit SHA, Python version where relevant) and that file paths/symbol names match your checkout.

### Step 2 — Integrate the report

Fill `investigation/report.md` using the required structure. For each section, include at least one concrete source citation and one sentence separating fact from interpretation/unknown. Keep it concise enough for another learner to read in 10–15 minutes.

### Step 3 — Evaluate candidates

In `investigation/contribution-hypothesis.md`, record two or three candidate areas (or explicitly conclude none is suitable yet) using the scoring dimensions above. For each include:

- evidence today and source paths/links;
- affected files/tests/docs to inspect;
- what is known versus unknown;
- current contribution-policy constraints;
- a reason to defer and the smallest safe next step (for example, draft a discussion question — do not post it automatically).

Do not claim an issue is available, assigned or approved unless you verified the current state. Do not claim any PR exists.

### Step 4 — Handoff and presentation

Perform the handoff test or a clean-shell walkthrough. Prepare a five-minute walkthrough covering: the snapshot, the map, one verified test/trace, one debugging insight, and the prioritized shortlist with uncertainties. Record the handoff result or self-walkthrough notes.

### Step 5 — Finalise

Update `commands-run.md` with the exact commands, outputs and UTC timestamps for the day. Check that no files outside your clone or `investigation/` folder were modified and `git status --short` in the clone is clean.

## Acceptance criteria

- [ ] The dossier includes all required sections and links or embeds the detailed evidence files.
- [ ] Every major claim is traceable to a source path, symbol, test, command output or official doc, with snapshot SHA/date present.
- [ ] Setup instructions are reproducible, or limitations are explicitly stated.
- [ ] Architecture, execution trace and at least three test behaviours are verified and cross-referenced.
- [ ] The debugging investigation states expected/actual, evidence, confidence and unresolved questions.
- [ ] At least two contribution opportunities are evaluated with scores, rationale, uncertainties, policy check and a reason to defer each (or a justified “none yet” conclusion).
- [ ] The handoff test or clean-shell walkthrough is recorded and at least one ambiguity was fixed.
- [ ] No unverified issue status, maintainer approval, PR submission or merge is claimed.
- [ ] No secrets or personal data appear; repository remains unmodified.

## Deliverables

- `investigation/report.md` — integrated codebase investigation dossier.
- `investigation/architecture-map.md`, `execution-trace.md`, `environment.md`, `test-map.md`, `bug-investigation.md`, `contribution-hypothesis.md` — refined evidence artefacts linked from the report.
- `investigation/commands-run.md` — complete command/evidence log with snapshot details.
- `investigation/evidence/` — runnable probes and trimmed redacted outputs.
- A five-minute walkthrough outline and handoff notes.
- A one-paragraph checkpoint answer.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX README](https://github.com/encode/httpx/blob/master/README.md) — project purpose and official links.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — current contribution policy, setup and checks.
- [HTTPX pull-request template](https://github.com/encode/httpx/blob/master/.github/PULL_REQUEST_TEMPLATE.md) — current scope and review checklist signals.
- [HTTPX documentation](https://www.python-httpx.org/) — official user documentation.
- [HTTPX issues](https://github.com/encode/httpx/issues) and [discussions](https://github.com/encode/httpx/discussions) — check current status and maintainer guidance.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — platform workflow basics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — contribution etiquette and process.
- [Complete Guide to Open Source - How to Contribute](https://www.youtube.com/watch?v=yzeVMecydCE) — optional video overview of contribution workflow.
- [Git & GitHub Crash Course for Beginners](https://www.youtube.com/watch?v=mAFoROnOfHs) — optional video refresher.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- `investigation/report.md` and the supporting evidence files.
- `investigation/contribution-hypothesis.md` with evaluated candidates.
- Handoff/walkthrough notes and the ambiguity you fixed.
- Updated `investigation/commands-run.md`.
- Checkpoint answer.

## Reflection

1. Which claim in your dossier has the weakest evidence, and what would strengthen it?
2. What did the handoff test reveal that you had assumed was obvious?
3. What is the smallest responsible next step for your top candidate, and what must be confirmed with maintainers first?
