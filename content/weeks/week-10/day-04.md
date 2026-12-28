# Week 10, Day 4 — Project idea analysis: turn an idea page into engineering requirements

**Global day:** 67  
**Session target:** 90 minutes  
**Goal:** Evaluate a specific project idea, understand its codebase and convert its description into questions, risks and a feasible technical direction.

## Learning objectives

By the end of this session, you can:

- Read a project idea page as a starting brief rather than a complete specification.
- Extract the user problem, current behaviour, desired outcome, deliverables, constraints and non-goals.
- Pin a repository snapshot by commit SHA and inspect the relevant modules, tests, documentation and interfaces.
- Convert vague claims into measurable questions about baseline, workload, correctness, dependencies and success criteria.
- Separate observed repository facts, evidence-backed inferences and open assumptions.
- Produce a project idea analysis brief with a repository map, risks and at least five specific questions for the community.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the project-contract model, codebase inspection method, estimation discipline and examples. |
| Exercise | 45 | Analyse one real historical or current project idea and draft the requirements brief. |
| Review | 15 | Check the independent challenge, verify evidence labels and complete the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Project idea:** a suggested area of work published by a mentoring organisation. It is an invitation to investigate and refine, not a complete contract or guaranteed 2027 project.
- **Repository snapshot:** the repository URL, default branch, commit SHA and inspection date that bound what you observed.
- **Deliverable:** an observable output produced by the project, such as a feature, test suite, migration, benchmark report or documentation update.
- **Acceptance criterion:** an observable condition that demonstrates a deliverable is complete.
- **Non-goal:** something explicitly outside the proposed work, included to make scope boundaries clear.
- **Vertical slice:** a small end-to-end implementation through the relevant layers that proves the approach or exposes unknowns.
- **Baseline:** the measured current behaviour or state against which a change is evaluated.
- **Assumption:** an unverified belief that must be labelled and, where possible, tested or turned into a question.

## 1. The engineering context

A project idea is a starting brief, not a complete specification. It often hints at a direction while leaving important engineering decisions open: which subsystem is involved, what current behaviour looks like, what existing interfaces must be preserved, how success will be measured, what tests are expected and what constraints the maintainers care about.

A proposal that repeats the idea page in polished language does not demonstrate understanding. The strongest preparation is to inspect the repository, trace the relevant code path, read the related tests and documentation, identify real constraints and formulate precise questions. That is the same investigation discipline practised in Weeks 8 and 9, now applied to a proposed project rather than a bug.

Remember the 2027 timing. The official [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) lists accepted organisations on **18 February 2027 at 18:00 UTC** and contributor discussions from **18 February to 14 March 2027**. If you analyse a historical idea before the 2027 list is published, label it `historical idea — 2027 scope and participation unconfirmed`. Do not claim that an organisation is participating in 2027 or that a mentor has confirmed the idea. Re-check the current project page after the accepted list is published.

## 2. Extract the project contract

For each project idea, identify what you know and what you do not:

- **Problem and users:** what user or developer problem does the project solve? Who experiences it?
- **Current behaviour:** what happens today? What is the relevant code path or limitation?
- **Desired outcome:** what should exist or work differently at the end?
- **Deliverables:** what concrete artifacts will be produced and how can they be inspected?
- **Technical requirements:** languages, frameworks, modules, data structures, APIs, formats, storage, build and test tooling, domain knowledge.
- **Constraints:** compatibility, performance, security, accessibility, documentation, review and licensing expectations.
- **Dependencies and interfaces:** what external services, libraries, teams or upstream projects does the work depend on?
- **Project size and time:** the FAQ describes approximately 90, 175 or 350 hours; do not assume a standard schedule without checking the current idea, programme timeline and mentor guidance.
- **Non-goals:** what will not be changed, so scope remains bounded.
- **Risks and unknowns:** what could make the work harder or invalidate the approach?

Watch for warning signs such as vague deliverables ("improve the platform"), no acceptance criteria, no identifiable repository or module, unspecified data access or a dependency on another team's unplanned work. At the same time, remember that an idea may be intentionally broad so contributors can discuss and refine it with maintainers. The goal is to identify what needs clarification, not to reject every incomplete description. Use the official [Finding the Right Project](https://google.github.io/gsocguides/student/finding-the-right-project) guide and, to understand what a well-scoped idea looks like from the other side, the [Mentor Guide: Making an Ideas Page](https://google.github.io/gsocguides/mentor/making-your-ideas-page).

## 3. Inspect the codebase and pin the snapshot

Choose one real project idea from a real organisation. It may come from a historical archive or another published project page if the 2027 list is not yet available. Read the idea page, follow its repository link and record:

```text
Organisation:
Project idea title:
Idea URL:
Repository URL:
Default branch:
Commit SHA inspected (git rev-parse HEAD):
Inspection date (UTC):
2027 status: confirmed / historical — unconfirmed
```

Then perform a focused investigation:

1. Locate the README, architecture or contributor documentation, build files and relevant modules.
2. Map the call path or data flow related to the idea. Record file paths, symbols and what you observed.
3. Identify existing tests around the relevant behaviour and run a small focused subset if the environment can be set up safely.
4. Look for open issues, discussions or prior pull requests that mention the idea. Check whether work is already underway.
5. Note compatibility constraints, public APIs, deprecations and documentation that would need updating.

Store detailed trace notes in a supporting file such as `gsoc-discovery/idea-research/` and keep the main brief readable. Every technical claim should point to a file, symbol, test, command output or source URL. Separate facts from hypotheses. For example, "the parser currently returns `None` on empty input" is an observation with a source line; "the fix probably belongs in the parser" is a hypothesis until you trace the caller and check tests.

## 4. Turn ambiguity into measurable requirements

An engineering brief becomes useful when vague goals are translated into observable questions. Consider the classic weak idea: "improve API performance." You cannot responsibly promise a percentage improvement before measuring. Convert it into questions:

- Which endpoint, client workflow or workload is affected?
- What is the current latency or throughput baseline, under what environment and dataset?
- What correctness constraints and compatibility guarantees must remain?
- What latency target or improvement matters to users?
- How will performance be measured, and what noise or variance is expected?
- Which regression tests and benchmarks must exist before and after the change?
- What trade-offs in memory, complexity or API design are acceptable?

The same pattern works for feature requests, refactors, documentation projects and migrations. For each deliverable, state the observable acceptance evidence. For each milestone, include familiarisation, design agreement, a minimal vertical slice, core implementation, tests/integration, documentation and final validation. Implementation is only part of the work; build, review, integration and mentor feedback take time too. Estimate uncertainty explicitly rather than producing a single false-precision number.

Use a lightweight YAML or Markdown scaffold to keep the brief consistent:

```yaml
idea:
  organisation: "Example Community"
  title: "Example project idea"
  source_url: "https://example.org/ideas/example"
  repository: "https://code.example.org/community/project"
  commit_sha: "replace-with-real-sha"
  status_2027: "historical — unconfirmed"
problem:
  user_problem: "What users need, with evidence"
  current_behaviour: "Observed behaviour with file/symbol references"
  desired_outcome: "What should change"
scope:
  deliverables: []
  non_goals: []
  acceptance_evidence: []
technical:
  relevant_modules: []
  interfaces: []
  tests: []
  risks: []
questions:
  - "Specific question one"
  - "Specific question two"
```

Do not claim that a mentor agreed to requirements unless you have a real, verifiable conversation. A published idea page is a source; an unsent question is a draft; a private plan is not an agreement.

## 5. Common mistakes and debugging

- **Copying the idea page as the brief.** Add repository evidence, a pinned snapshot and your analysis.
- **Inventing requirements or performance targets.** Mark assumptions as questions and measure before promising numbers.
- **Skipping the codebase.** An idea cannot be evaluated from its title alone; inspect the relevant modules and tests.
- **Forgetting codebase setup constraints.** If the environment cannot be built, record what you tried and what remains unknown rather than claiming success.
- **Treating historical ideas as confirmed 2027 projects.** Label them clearly and re-check after the official 2027 organisation list is published.
- **Ignoring non-goals and dependencies.** Unbounded scope or unplanned external dependencies make a plan fragile.
- **Asking vague or premature questions.** Ask specific questions after reading the docs and code; do not ask mentors to design the proposal for you.
- **Fabricating mentor input or repository activity.** Cite only what you actually observed; unresolved items belong in the open-questions list.

## 6. Practical task: build the project idea analysis brief

### Step 1 — Select and snapshot one project idea

Choose one real project idea from a real organisation. Record the idea URL, repository URL, default branch, commit SHA and inspection date. Label its 2027 status honestly. If the 2027 list is not yet published, mark it historical/unconfirmed.

### Step 2 — Map the relevant codebase

Inspect the README, contributor guide, relevant modules, tests and documentation. Write a short repository map focused on the idea: entry points, relevant files/symbols, data flow, test locations and build/test commands you attempted. Record exact results and any limitations.

### Step 3 — Draft requirements and non-goals

Write `gsoc-discovery/project-idea-analysis.md` with the problem, current behaviour, desired outcome, deliverables, acceptance evidence, technical requirements, dependencies, non-goals and risks. Separate observed facts from hypotheses and list the evidence behind each requirement.

### Step 4 — Create at least five specific questions

Write at least five questions that would genuinely help clarify scope or implementation. Prioritise questions not already answered by documentation. Distinguish technical questions from process questions. Keep them answerable and specific; do not ask whether you will be selected or ask a mentor to write your proposal.

### Step 5 — Complete the independent challenge

Rewrite the idea "improve API performance" into a set of measurable questions about workload, baseline, target, correctness constraints, measurement method and regression tests. Explain why you cannot promise a percentage improvement before measuring. Apply the same scrutiny to your chosen idea and list what evidence would change your verdict.

**Checkpoint:** Confirm that the brief cites a real idea and pinned repository state, distinguishes historical/unconfirmed status, separates facts from hypotheses, contains measurable deliverables and risks, and includes at least five specific questions. Do not claim mentor approval or a confirmed 2027 project.

## Acceptance criteria

- The analysis is grounded in a real idea page and a repository snapshot with commit SHA and date.
- It contains a repository map with relevant files, symbols, tests and observed limitations.
- Requirements include problem, current behaviour, deliverables, acceptance evidence, dependencies, non-goals and risks.
- At least five specific, answerable questions are recorded, with facts separated from assumptions.
- Historical participation and unverified scope are labelled clearly; no mentor interaction or 2027 confirmation is fabricated.

## Deliverables

- `gsoc-discovery/project-idea-analysis.md` containing the requirements brief, repository map, risks and at least five questions.
- Supporting trace or notes if needed under `gsoc-discovery/idea-research/`.

## Assigned lecture and learning resources

- [Finding the Right Project](https://google.github.io/gsocguides/student/finding-the-right-project) — comparing project ideas and asking good questions.
- [Mentor Guide: Making an Ideas Page](https://google.github.io/gsocguides/mentor/making-your-ideas-page) — what a well-scoped project idea communicates.
- [GSoC resources](https://developers.google.com/open-source/gsoc/resources) — official contributor and mentor resources.
- [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) — project sizes, proposals and AI guidance.
- [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) — official organisation and application dates.
- [GitHub: About issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues) — issue investigation and tracking context.
- [GSoC archive](https://summerofcode.withgoogle.com/archive/) — historical project ideas for research practice; not confirmation of 2027 participation.

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Organisation-specific guidance takes precedence for that community's project and communication expectations. Re-check time-sensitive information immediately before acting.

## Evidence to submit

- The completed `gsoc-discovery/project-idea-analysis.md` deliverable.
- Source URLs, commit SHA and the date checked.
- A short evidence log: observed fact, source/evidence, interpretation and unresolved question.
- One next action with a deadline.

## Reflection

1. Which assumption in your brief would be most expensive if it were wrong?
2. Which question would you ask first, and why is it not already answered by documentation?
3. What would make you decide this project is not a good fit for now?
