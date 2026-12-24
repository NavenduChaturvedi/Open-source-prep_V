# Day 6 — First contribution simulation

## Learning targets
Complete a small end-to-end contribution workflow in a repository you control, from fork/branch to pull request and review.

## Lecture (25 min)

### 1. Choose a contribution with real value
Good beginner contributions can include:
- clarifying an ambiguous setup instruction;
- adding a missing prerequisite;
- correcting a broken command after reproducing it;
- adding a focused test for an existing behaviour;
- improving an example so it actually runs.

A typo-only change is not automatically useful. Do not invent technical claims to fill documentation gaps.

### 2. Reproduce before changing
For a bug:
1. Read the report and existing discussion.
2. Check whether the bug still occurs on the current version.
3. Record environment and exact steps.
4. Reduce the reproduction to the smallest useful example.
5. Decide whether you understand the expected behaviour.

For documentation:
1. Follow the documented steps in a clean environment if practical.
2. Identify the exact confusing or incorrect instruction.
3. Verify the replacement against the current project.

### 3. Keep the change small
A first PR should be narrow enough that a maintainer can understand it quickly. Avoid bundling unrelated refactors, formatting changes, and feature requests.

## Demonstration (15 min)
Create a small practice repository under your own account, or use a repository you own from earlier work. Add a `CONTRIBUTING.md` with a simple instruction, fork it from a second test account only if available, or use a second branch to simulate the workflow. For the core mechanics, a self-owned practice repo is sufficient.

## Guided practice (20 min)
In your practice repository:
1. Create a branch `docs/first-contribution`.
2. Improve one paragraph in README or add a missing usage example.
3. Check accuracy.
4. Run any relevant checks.
5. Inspect `git diff`.
6. Commit and push.
7. Open a PR into the repository's default branch.
8. Complete the PR description.

## Independent challenge (15 min)
Review your own PR as if you were a maintainer. Write one review comment, make one requested improvement, push the update, and confirm the PR diff changes.

## Exit check (10 min)
1. Why should a contribution be narrow?
2. What should happen before claiming a bug is fixed?
3. Why is a self-review useful before asking for maintainer review?

## Evidence (5 min)
Save the PR URL (if public), title, description, changed files, checks run, and one lesson learned. If the repository is private, keep the evidence local.

## Further reading
- GitHub Docs — Contributing to open source: https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source
- GitHub Docs — Writing code for a project: https://docs.github.com/en/pull-requests/concepts/writing-code-for-a-project
