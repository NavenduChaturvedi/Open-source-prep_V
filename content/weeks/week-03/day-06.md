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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A first contribution is not a race to create a PR. Start by understanding a real problem. Good first changes can include fixing an incorrect setup step, adding a missing test for existing behaviour, improving an unclear example, or reproducing a bug and documenting the evidence. A typo-only PR is not inherently valuable; accuracy and usefulness matter.

For a bug, reproduce it before changing code. Record version, environment, exact steps, expected result and actual result. Reduce the problem to the smallest case. Read nearby code and existing tests. Decide what behaviour should be preserved. Then make the smallest change that addresses the root cause and add a regression test where appropriate.

For documentation, execute the instructions if practical. Check commands, version numbers, paths and output. A technically incorrect “improvement” makes the project worse. Before submitting, inspect `git diff`, run relevant checks and self-review as if you were the maintainer.

## Worked example: reason before running

Suppose README says `python app.py` but the project actually uses `python -m package`. Do not edit the README based on a guess. Clone the repository, follow the documented setup, inspect the package structure and verify the correct invocation. Record the environment and test the replacement command before proposing it.

## Guided investigation

In a repository you control, create a small documentation issue and a branch. Make one accurate improvement, run relevant checks, inspect the diff and open a PR. Then leave a mock review comment, make the requested refinement and push the update. Keep this practice PR separate from real projects.

## Common mistakes and how to recover

Do not manufacture issues to create contribution activity. Do not submit an unverified technical claim. Do not change unrelated formatting or files. Do not open a real PR merely to practise mechanics; use your own repository for simulation.

## Why this matters in open-source engineering

A small, correct contribution teaches the complete lifecycle: investigation, implementation, verification, communication and revision. These are the skills that matter when joining a GSoC project.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[GitHub Skills — Introduction to GitHub](https://github.com/skills/introduction-to-github)** — Complete the branch → commit → pull request → merge exercise independently.
- **[Contributing to Open Source — James Pearce / freeCodeCamp](https://www.youtube.com/watch?v=mklEhT_RLos)** — Use relevant workflow sections only when you need a demonstration; prioritise doing the exercise yourself.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
