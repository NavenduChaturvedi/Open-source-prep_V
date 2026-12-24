# Day 2 — Reproduction: Turn a Report into Evidence

**Target time:** 90 minutes

## Learning goals
- Convert an issue description into a minimal reproduction.
- Record environment, inputs, expected and actual results.
- Reduce variables without changing the reported behaviour.
- Identify missing information and ask a focused question.

## Lecture (20 min)
### 1. A useful reproduction is specific
Record:
- repository commit/branch;
- runtime and dependency versions;
- operating system when relevant;
- exact setup steps;
- exact command or user action;
- smallest input that triggers the behaviour;
- expected result;
- actual result;
- frequency/repeatability.

Do not paste access tokens, private URLs, personal data or unredacted logs into public issues.

### 2. Minimise the reproduction
Remove irrelevant steps and data while preserving the failure. Try a fresh environment or the project's documented setup if practical. Change one variable at a time.

### 3. Expected versus actual
“Doesn't work” is not a reproduction. State what should happen and what actually happens. If the expected behaviour is unclear, inspect docs/tests or ask maintainers.

### 4. Failed reproduction is still information
If you cannot reproduce:
- record exact steps and environment;
- note what you tried;
- identify missing conditions;
- avoid claiming the bug is invalid or fixed.

## Guided work (40 min)
1. Follow the issue's steps from a clean baseline.
2. Record versions and commands.
3. Create the smallest input or fixture that triggers the behaviour.
4. Repeat once to confirm consistency.
5. If the report is incomplete, draft one concise clarification question.

## Independent exercise (20 min)
Complete `reproduction.md`. Include expected/actual output, environment and a minimal reproduction. Redact sensitive data.

## Exit check (10 min)
What makes a reproduction minimal? Why record the commit and runtime versions? What should you report if the behaviour does not reproduce?

## Evidence
A maintainer should be able to follow your steps without guessing.

## References
- GitHub issue forms: https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests
- Creating a minimal reproducible example (Stack Overflow guidance): https://stackoverflow.com/help/minimal-reproducible-example
