# Week 9 Revision — From Issue to Contribution

## Triage
- Read issue context, comments, labels, linked work and project instructions.
- Search open and closed issues for duplicates.
- A newcomer label is a clue, not a promise.
- Proceed only when scope, status, reproduction and process are clear.

## Reproduction
- Record commit, runtime, environment, exact steps, input, expected and actual result.
- Minimise while preserving the behaviour.
- Redact secrets and personal data.
- If it does not reproduce, document what you tried; do not invent certainty.

## Regression tests
- Use the existing test architecture and fixtures.
- Assert observable behaviour.
- A regression test should fail before the fix for the expected reason.
- Keep tests deterministic and focused.

## Fix
- Identify the earliest confirmed divergence.
- Make the smallest correct change.
- Preserve contracts and project conventions.
- Avoid unrelated refactoring, formatting and dependency upgrades.

## Validation
- Run new test, focused module, related suite and required project checks.
- Distinguish change-caused failures from pre-existing or environment failures.
- Report exactly what ran.
- Inspect `git status`, `git diff --check`, `git diff --stat` and full diff.

## Pull request and review
- Explain problem, motivation, implementation, tests and limitations.
- Link issues accurately; use closing keywords only when appropriate.
- Respond to review with evidence and respectful questions.
- A PR is a collaboration, not a demand for acceptance.

## Glossary
- **Triage:** assessing an issue's relevance, clarity, status and priority.
- **Reproduction:** repeatable steps demonstrating behaviour.
- **Regression test:** test preventing a previously observed defect from returning.
- **Minimal diff:** smallest coherent set of changes solving the task.
- **Review:** evaluation and discussion of proposed changes.
- **CI:** automated checks run by the project's integration system.
