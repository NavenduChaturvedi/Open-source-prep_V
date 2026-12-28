# Week 9, Day 7 — Maintainer review simulation and contribution dossier

**Global day:** 63  
**Session target:** 90 minutes  
**Goal:** Respond to review feedback, refine the patch and produce a complete evidence-backed contribution dossier.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Review is collaboration, not a verdict on you

A pull request is a proposal. Reviewers may request a different design, more tests, clearer naming, documentation or no change at all. Treat feedback as information about project expectations and user risk. Do not interpret a requested revision as a personal attack, and do not accept every suggestion without understanding it. Technical disagreement is appropriate when it is evidence-based and respectful.

Read each comment carefully. Classify it: correctness, scope, style, test coverage, compatibility, documentation, maintainability or question. Reply with the change made, evidence, or a concise explanation. If a comment is ambiguous, ask what outcome the reviewer expects rather than guessing.

## 2. Make review revisions traceable

For each requested change, record the comment, action, affected files and validation. Keep the history understandable. If you update a commit or push a new revision, explain the important difference. Do not resolve a conversation you have not addressed unless project norms say otherwise.

If you disagree, explain the user-visible impact and evidence. Offer an alternative. Avoid phrases that sound dismissive. The goal is a better patch, not winning an argument.

## 3. Understand possible outcomes

A PR may be merged, revised, closed without merge, redirected into a discussion, or left waiting. None of these alone measures your worth as a developer. A contribution can still be valuable if it leads to a clearer issue, improved reproduction, documentation, test or decision. Respect maintainers' time and project priorities.

For the academy exercise, simulate a maintainer review using a checklist or peer review. Do not fabricate an actual maintainer comment. Clearly label simulated feedback. If a real maintainer responds, quote only the relevant short excerpt and follow the actual request.

## 4. Final contribution dossier

Assemble:
1. Issue/discussion selection memo and project-policy check.
2. Base commit SHA and branch details.
3. Minimal reproduction and expected/actual behaviour.
4. Regression test and evidence it failed before the fix.
5. Implementation summary and root-cause explanation.
6. Validation table with exact commands and honest outcomes.
7. Final diff summary and commit history.
8. PR description or clearly labelled simulated PR.
9. Review comments, responses and follow-up changes.
10. Reflection: what you would do differently next time.

## Practical capstone

Conduct a peer review using the dossier and patch. Ask the reviewer to identify one correctness concern, one maintainability concern and one missing test. Address or explicitly reason about each. Rerun relevant checks after revisions.

**Acceptance criteria:** the dossier tells a coherent story from issue to proposed contribution; all evidence is reproducible; simulated and real events are clearly distinguished; review feedback is addressed professionally; no unverified merge/submission claims are made.

**Debugging challenge:** receive a deliberately vague review comment such as “this needs to be safer”. Write the clarifying question you would ask and list the evidence needed before changing code.

**Checkpoint:** what did you learn about the difference between writing code for yourself and changing a project maintained by other people?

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
