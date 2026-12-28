# Week 9 — From Issue to Open-Source Contribution

**Duration:** 7 × 90 minutes (30-minute lesson, 45-minute exercise, 15-minute review each day; Day 7 includes a 15-minute quiz assessment)  
**Case-study repository:** [`encode/httpx`](https://github.com/encode/httpx)  
**Main deliverable:** A complete contribution dossier — from issue triage through reproduction, regression test, focused fix, validation, Git/PR communication and review response

## Why this week matters

Open-source contribution is not “find issue, write code, open PR.” It is a disciplined sequence: understand project policy and maintainer expectations, decide whether a report is actionable, reproduce the behaviour, identify the earliest divergence, protect the contract with a meaningful regression test, make the smallest correct change, validate honestly, explain the change clearly and respond constructively to review.

This week continues with **HTTPX**, the repository investigated in Week 8. Verify the repository's current contribution guide and PR template before any public action; policies and maintainer priorities change. At the curriculum snapshot (2026-12-28, commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20`), the guide asks contributors to begin many proposals as discussions, and the PR template states that HTTPX is in low-level maintenance.

## Outcomes

By the end of the week, you should be able to:

1. Triage contribution opportunities across clarity, reproducibility, scope, risk and maintainer alignment, ending in `proceed`, `ask first` or `defer`.
2. Turn a selected task into a deterministic minimal reproduction, observable acceptance criteria and an evidence-backed problem statement.
3. Write a focused regression test that fails on the unmodified baseline for the intended reason.
4. Implement the smallest correct fix for the root cause while preserving local conventions and compatibility.
5. Validate layered checks, inspect the complete diff, self-review like a maintainer and report results honestly.
6. Prepare a clean Git branch and professional PR draft that follow project templates and avoid unverified claims.
7. Respond to review feedback with evidence and assemble a truthful contribution dossier.

## Seven-day progression

1. **Issue triage** — current policy, issue/discussion history, five-dimension decision memo and explicit `proceed` / `ask first` / `defer` decision.
2. **Reproduction and acceptance criteria** — minimal deterministic reproduction, baseline evidence, observable Given/When/Then criteria and first divergence.
3. **Regression tests** — project conventions, arrange/act/assert, red baseline proof, determinism and avoiding false positives.
4. **Smallest correct change** — root cause, causal chain, compatibility, sync/async and opt-out paths, reviewable diff.
5. **Validation and self-review** — layered tests, static checks, full diff inspection, risk assessment and honest validation table.
6. **Git workflow and PR communication** — focused branch/commits, remote safety, template-aligned PR body, accurate issue references and limitations.
7. **Maintainer review simulation and contribution dossier** — classify and respond to feedback, rerun affected checks, finalize dossier and retrospective.

## Two valid tracks

- **Real-candidate track:** use a current issue/discussion only after verifying status, scope and project policy. Branch from the documented base and contribute publicly only if current maintainer guidance allows it.
- **Local simulation track:** use the clearly labelled controlled helper in `contribution/lab/redirect_helper.py`. Its documented `follow_redirects` contract gives you a realistic defect to reproduce, test, fix, review and document. Never present a local simulation as an HTTPX defect or publish it as an upstream issue/PR.

## Deliverables

```text
contribution/
  issue-assessment.md
  reproduction.md
  change-summary.md
  test-evidence.md
  pull-request.md
  review.md
  dossier.md
  retrospective.md
  lab/
    redirect_helper.py
    tests/test_redirect_helper.py
  evidence/
    repro_redirect.py
    baseline-output.txt
    regression-red.txt
    after-fix-output.txt
    final.diff
```

## Quality standard

The change should be small, explainable, tested and consistent with project conventions. Every validation result must be labelled honestly as pass, fail, skipped or blocked; every simulated action must be labelled as simulation; every issue link, approval or merge claim must be verified. A well-documented `defer` or decision not to submit is a valid, responsible outcome.
