# Week 9 — From Issue to Contribution

**Duration:** 7 × 90 minutes  
**Main deliverable:** A small, reviewable contribution or a complete contribution simulation

## Why this week matters
Open-source contribution is not “find issue, write code, open PR.” It is a disciplined sequence: understand project expectations, evaluate whether the report is actionable, reproduce the behaviour, identify the smallest correct change, protect it with a regression test, run relevant checks, explain the change and respond to review.

## Outcomes
By the end of the week, you should be able to:
1. Triage an issue for clarity, relevance, duplication and suitability.
2. Build a minimal, repeatable reproduction.
3. Ask maintainers a precise question when needed.
4. Convert observed behaviour into a failing regression test.
5. Implement a minimal fix without unrelated refactoring.
6. Run project checks and inspect your final diff.
7. Write a useful PR description and respond constructively to review.

## Pick the right task
Prefer a task that is:
- small enough to understand within a few sessions;
- reproducible with a documented environment;
- within a part of the codebase you mapped in Week 8;
- consistent with maintainer contribution rules;
- not already being actively handled;
- testable without privileged access or sensitive data.

Documentation, tests and small bug fixes can be valuable contributions. Do not assume code changes are inherently more impressive.

## Contribution simulation options
**Option A — Real contribution:** Follow the repository's process and submit a small change if the issue is available and maintainers' guidance supports it.

**Option B — Local simulation:** Use a suitable closed issue, a deliberately chosen behaviour, or a local improvement. Do not open a public issue or PR pretending the task was requested or approved.

## Deliverables
```text
contribution/
  issue-assessment.md
  reproduction.md
  change-summary.md
  test-evidence.md
  pull-request.md
```

## Quality standard
The change should be small, explainable, tested and consistent with project conventions. A well-documented decision not to contribute is better than a careless PR.
