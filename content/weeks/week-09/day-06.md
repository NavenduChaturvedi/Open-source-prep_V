# Day 6 — Write a Pull Request Maintainers Can Review

**Target time:** 90 minutes

## Learning goals
- Write a concise PR title and description.
- Explain the problem, solution, tests and limitations.
- Link issues using repository conventions.
- Respond constructively to review comments.

## Lecture (20 min)
### 1. A PR description is an engineering handoff
A useful description answers:
- What problem does this solve?
- Why is the change needed?
- What changed?
- How was it tested?
- What limitations or risks remain?
- Which issue does it close or relate to?

Do not make reviewers reconstruct the motivation from the diff.

### 2. Keep the PR focused
One PR should normally represent one coherent change. Include screenshots only when they demonstrate a UI change and contain no private information. Do not include unrelated commits or generated files.

### 3. Link issues correctly
Use the project's convention. GitHub keywords such as `Closes #123` can close an issue when the PR is merged into the default branch. Do not use closing keywords for an issue that the PR does not actually resolve.

### 4. Review is collaboration
When a reviewer comments:
- read the whole comment and understand the concern;
- ask a precise question if unclear;
- explain reasoning with evidence, not defensiveness;
- make the requested change when appropriate;
- push a focused follow-up commit;
- mark conversations resolved only when the concern is addressed and the platform workflow permits it.

A requested change is not a personal insult. A maintainer may reject a contribution because it conflicts with project direction.

## Guided work (40 min)
Draft a PR using `pull-request-template.md`. Ask a peer to review it, or simulate a maintainer review by checking clarity, scope, test evidence and project conventions.

If making a real PR, verify the target branch and repository contribution rules before publishing.

## Independent exercise (20 min)
Write one response to a hypothetical review comment that asks for a test covering an edge case. Keep it respectful and specific. Do not claim you changed code unless you actually did.

## Exit check (10 min)
What information should a PR description contain? When should you use `Closes #...`? What makes a review response constructive?

## Evidence
A PR draft or actual PR URL, plus one simulated or real review-response note.

## References
- About pull requests: https://docs.github.com/en/pull-requests
- Creating a pull request: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request
- Reviewing proposed changes: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests
