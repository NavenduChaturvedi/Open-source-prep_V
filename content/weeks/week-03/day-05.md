# Day 5 — Pull requests and code review

## Learning targets
Understand a PR as a proposal; prepare a useful PR description; inspect a diff; respond to feedback and update a branch.

## Lecture (25 min)

### 1. Pull request anatomy
A pull request proposes changes from a source branch into a base branch. It gives maintainers a place to:
- inspect the diff;
- discuss design and implementation;
- run automated checks;
- request changes;
- approve and merge.

A PR is not the same as a commit. A PR can contain multiple commits and can be updated as the contributor pushes more commits to its source branch.

### 2. Base and compare
For a fork-based contribution:
- **base repository/branch:** original project and target branch;
- **head repository/branch:** your fork and your feature branch.

Always check these carefully before opening the PR. Accidentally targeting your own main branch or the wrong upstream branch can make the PR meaningless.

### 3. Write a reviewer-friendly description
A useful PR description answers:
- What problem does this solve?
- What changed?
- Why is this approach appropriate?
- How was it tested?
- What limitations or risks remain?
- Which issue does it address, if applicable?

Use screenshots or short recordings for UI changes when they genuinely help. Include test output or reproducible test steps for code changes.

### 4. Review etiquette
When receiving feedback:
1. Read the full comment.
2. Ask for clarification if the requested change is unclear.
3. Make the change on the same branch.
4. Run relevant tests.
5. Commit and push.
6. Reply with what changed and where.

When reviewing someone else's work, be specific and respectful. Explain the consequence of a concern and suggest a path forward. Critique code, not people.

### 5. Checks and merge
A PR may run CI checks such as tests, linting, type checks, or builds. Green checks are useful evidence, not proof that the change is correct. Read failures and project-specific merge requirements.

## Demonstration (15 min)
Open the GitHub pull request quickstart and inspect the example workflow. Look at an actual merged PR in a well-maintained repository. Read its description, changed files, review comments, and checks.

## Guided practice (20 min)
Use a practice repository you control. Draft a PR description for a documentation change. Use the template in `templates/pull-request-template.md`. Then inspect the diff as if you were the maintainer:
- Is the change within scope?
- Is the wording clear?
- Does it introduce inaccurate information?
- Is evidence/test information adequate?

## Independent challenge (15 min)
Write a mock review with:
- one positive observation tied to a specific line or behaviour;
- one question about an unclear decision;
- one actionable requested change, if needed.

Avoid vague comments like “bad code” or “looks good” with no reasoning.

## Exit check (10 min)
1. What do base and head refer to in a PR?
2. Why is a PR description useful even when the diff is visible?
3. How should you respond to requested changes?

## Evidence (5 min)
Save the PR description and mock review.

## Further reading
- GitHub Docs — Pull request quickstart: https://docs.github.com/en/pull-requests/get-started/pull-request-quickstart
- GitHub Docs — About pull requests: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests
- GitHub Docs — Reviewing proposed changes: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/about-pull-request-reviews
