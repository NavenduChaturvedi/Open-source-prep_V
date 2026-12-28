# Week 8, Day 7 — Codebase investigation dossier and contribution shortlist

**Global day:** 56  
**Session target:** 90 minutes  
**Goal:** Synthesize the week into a useful, evidence-backed dossier and identify contribution opportunities without prematurely editing upstream code.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Why synthesis matters

After six days of reading and testing, you should not have six disconnected notes. A contributor needs a compact map that helps them return to the project later. The dossier is not a school essay; it is an operational document. It should answer “How do I get oriented again?” and “Where can I safely investigate next?”

The strongest dossier links claims to evidence: paths, symbols, test names, commands, commit SHA and official documentation. Avoid vague statements such as “the project is modular” unless you show the boundary and why it matters. Avoid copying the README. Summarize only what helps a future contribution.

## 2. Required dossier structure

1. **Project profile:** purpose, users, license, supported Python range, repository URL and inspected SHA.
2. **Health signals:** release activity, CI, issue/PR responsiveness, docs and maintenance evidence. State limits of your assessment.
3. **Local setup:** exact commands, interpreter, dependencies, required ports/services and known deviations.
4. **Architecture map:** major components, responsibilities, dependency direction and one vertical slice.
5. **Execution trace:** test node ID, runtime path, observed values and assertions.
6. **Test map:** normal path, error path, edge case, fixtures and coverage gaps.
7. **Bug investigation:** reproduction, expected/actual, environment, evidence and unresolved questions.
8. **Contribution shortlist:** two or three candidate areas with rationale, difficulty, affected files and missing information.

## 3. Evaluate contribution opportunities

A useful contribution opportunity has a clearly described problem, a reproducible behaviour or bounded documentation gap, an understandable scope, and a plausible test. It should align with project direction and maintainer expectations. Avoid issues that require deep protocol expertise until you can explain the affected code path. Avoid “I can rewrite this whole module” as a first contribution.

Score each candidate from 1–3 for clarity, scope, testability, prerequisite knowledge and maintainer alignment. This score is a prioritization aid, not an objective truth. Include one reason to defer each candidate. A mature contributor knows when not to start.

For HTTPX, read the contribution guide carefully. It encourages starting with discussion for potential issues and feature ideas. Respect that. A candidate can be a discussion topic rather than an issue to claim immediately.

## 4. Peer handoff test

Give the dossier to someone who has not followed your investigation. Ask them to locate the entry point, run one test and explain the chosen vertical slice. If they cannot do it, identify the missing instruction or unsupported assumption. A dossier is successful when it transfers understanding, not when it looks polished.

## Practical capstone

Complete the dossier and present a five-minute walkthrough. Include a map, a verified test, one debugging insight and a prioritized shortlist. Keep secrets and personal data out of screenshots and logs.

**Acceptance criteria:** all claims are traceable, setup steps are reproducible, one execution path is verified, three tests are mapped, and at least two contribution opportunities are evaluated with uncertainty clearly stated.

**Debugging challenge:** ask a peer to follow your setup guide from a clean clone. Record the first ambiguous step and improve it.

**Checkpoint:** which part of your dossier would save the next contributor the most time, and how do you know?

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
