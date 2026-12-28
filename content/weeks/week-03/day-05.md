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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A pull request (PR) proposes merging changes from a head branch into a base branch. It is a conversation and review surface around a diff. A PR may contain multiple commits and can be updated as you push more commits to the same source branch. The base repository/branch is where the change is intended to land; the head repository/branch contains the proposed work.

A reviewer-friendly PR description answers: what problem is being solved, why this approach, what changed, how it was tested, and what limitations remain? Link the relevant issue when appropriate. Keep the scope narrow. A 3-line change with a clear reason is often easier to review than a 40-file change mixing refactors, formatting and features.

Review comments should be specific and actionable. Explain the behaviour or risk, ask a genuine question when uncertain, and suggest a path forward. CI checks can run tests, linting, type checks and builds. Green checks are evidence that configured checks passed; they do not prove the change is correct or complete.

## Worked example: reason before running

Example: a PR changes how empty CSV rows are handled. A useful description states the previous behaviour, the new expected behaviour, the implementation summary, the test added for an empty row, the command used to run tests and any compatibility concern. A reviewer can now evaluate both intent and evidence.

## Guided investigation

Open a merged PR in a mature project. Read its description, base/head, changed-files tab, review comments and checks. Then write a mock PR description for your practice repository and review it against the project's template. Include test evidence, not “works on my machine.”

## Common mistakes and how to recover

Do not open a PR against the wrong base branch or your own default branch by accident. Do not treat review feedback as a personal attack. Do not claim tests passed if you did not run them. Do not mark a conversation resolved unless the requested change or explanation is actually addressed.

## Why this matters in open-source engineering

GSoC mentors assess how contributors communicate and respond to review, not just whether code compiles. A thoughtful PR is a demonstration of engineering judgement.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Contributing to Open Source — James Pearce / freeCodeCamp](https://www.youtube.com/watch?v=mklEhT_RLos)** — Watch contribution, commit and maintainer-feedback sections around 01:58:08–02:16:59.
- **[About pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests)** — Study the PR purpose, review and merge lifecycle.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
