# Week 9, Day 4 — Implement the smallest correct fix

**Global day:** 60  
**Session target:** 90 minutes  
**Goal:** Use the reproduction and regression test to make a focused change that follows local conventions and avoids unrelated refactoring.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Fix the cause, not the visible symptom

Once the regression test captures the defect, trace the root cause. The final exception or incorrect response may occur far downstream from the mistake. Identify the first invalid state or missing decision. Explain the causal chain before changing code.

A good contribution is usually the smallest change that satisfies the agreed behaviour. Small does not mean clever or cryptic. It means limited scope, clear intent and minimal risk. Avoid broad refactors, formatting entire files, renaming unrelated symbols or changing public APIs unless the issue requires it and maintainers agree.

## 2. Follow local conventions

Read nearby code and recent changes. Match typing style, naming, error handling, docstring conventions and helper patterns. If the project uses a specific abstraction, use it rather than introducing a competing one. Do not add a dependency for a problem the standard library or existing project utilities already solve.

Check compatibility. A library may support multiple Python versions and platforms. Avoid syntax or APIs unavailable in the declared support range. Check optional dependencies and async behaviour if the affected path supports them. Do not assume the version installed on your laptop is the only supported version.

## 3. Keep the diff reviewable

Before and after the change, inspect `git status` and `git diff`. Keep generated files, local databases, `.env` files, caches and editor settings out of the patch unless explicitly required. A patch should make it obvious which lines implement the fix and which tests protect it.

Use comments to explain non-obvious reasoning, not narrate each line. Update documentation only if user-visible behaviour or usage instructions changed. If the change alters a public contract, pause and seek maintainer guidance rather than silently making a compatibility decision.

## 4. Verify the causal fix

Run the regression test first. Then run the narrow related test module and the project-prescribed checks. Confirm the original reproduction now behaves as expected. If the fix makes the test pass but breaks another case, revisit the root cause. Do not modify the test to hide a failure.

## Practical implementation lab

Implement the agreed fix on a focused branch. Submit a short engineering note with root cause, chosen approach, alternatives considered, compatibility impact, changed files and test evidence. If maintainers have not approved the task, keep the patch local and clearly label it as a learning exercise.

**Acceptance criteria:** the regression test changes from failing to passing, related tests remain green, the diff contains only necessary changes and the implementation follows project conventions.

**Debugging challenge:** review your own patch and identify one plausible edge case it does not cover. Either add a justified test or explain why it is outside the issue's scope.

**Checkpoint:** what made your fix the smallest correct fix rather than merely the smallest code change?

## Assigned resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study codebase.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — follow project-specific contribution policy and developer workflow.
- [HTTPX documentation](https://www.python-httpx.org/) — official user-facing behaviour and API reference.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — platform workflow and issue/PR basics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — community practices and communication.
- [Git documentation](https://git-scm.com/docs) — reference for commands and concepts used in this lesson.

**Resource rule:** repository branches and docs evolve. Record the commit SHA used for source inspection and prefer the project's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one.

## Evidence to submit

- A concise artifact appropriate to this lesson (map, trace, test, report or PR draft).
- Exact repository commit SHA and commands used.
- At least one piece of direct evidence: test output, source path/symbol, Git diff or reproduction output.
- A short note separating observed facts, interpretations and unresolved questions.

## Reflection

1. What did you verify rather than assume?
2. What would a maintainer or another learner need to reproduce your result?
3. What remains uncertain, and what is the next smallest investigation?
