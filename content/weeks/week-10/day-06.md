# Week 10, Day 6 — Proposal design: scope, milestones, risks and evaluation evidence

**Global day:** 69  
**Session target:** 90 minutes  
**Goal:** Design a technically credible project proposal outline that connects a real problem to feasible deliverables, milestones and validation.

## Learning objectives

By the end of this session, you can:

- Treat a proposal as an engineering plan that helps mentors evaluate understanding, scope and feasibility rather than as an essay contest.
- Ground the proposal in a real project idea, repository snapshot and community context without claiming an unconfirmed 2027 project.
- Structure a proposal with a clear problem, current state, goals, non-goals, technical design, interfaces, validation and references.
- Convert vague goals into measurable deliverables and acceptance evidence with realistic dependencies.
- Build a milestone plan that includes community bonding, review checkpoints, testing, documentation, integration and buffer time.
- Maintain a risk register with triggers, mitigations and fallback options, separating essential scope from stretch work.
- Check the organisation's AI and authorship policy and ensure the final proposal prose is written by the learner.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the proposal contract, milestone design, estimation, risk practice and authorship boundaries. |
| Exercise | 45 | Draft the proposal skeleton, milestone table and risk register for one selected project idea. |
| Review | 15 | Check scope, dependencies, evidence and policy compliance, then complete the independent challenge and checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Proposal:** a written plan explaining a problem, its context, the proposed technical approach, deliverables, validation, timeline and risks. It is a planning document, not a guarantee of selection or a substitute for understanding the codebase.
- **Scope:** the work included in a project and the boundaries around it. Clear scope protects both the contributor and the maintainers from hidden expectations.
- **Non-goal:** something explicitly excluded from the proposal so that readers do not assume it will be built or changed.
- **Deliverable:** an observable output such as a feature, API, test suite, migration, benchmark, documentation update or evaluation report.
- **Acceptance evidence:** the observable result, command, test, benchmark, review or artefact that demonstrates a deliverable is complete.
- **Milestone:** a bounded checkpoint with a demonstrable outcome, tasks, dependencies, acceptance evidence and a fallback if delayed.
- **Vertical slice:** a small end-to-end implementation through the relevant layers that proves the approach or exposes integration risks early.
- **Baseline:** the measured current behaviour or state against which a change and its evaluation will be compared.
- **Dependency:** an internal or external requirement that must be satisfied before work can proceed, such as a reviewed design decision, API, upstream release or test fixture.
- **Buffer:** explicitly planned time for review latency, debugging, integration and uncertain work. It is not unfinished scope hidden in the schedule.
- **Risk register:** a structured list of risks with likelihood, impact, early warning trigger, mitigation and fallback.
- **AI disclosure:** an accurate record of any permitted AI assistance and how the output was verified. Some organisations prohibit AI use entirely.

## 1. The engineering context

A strong proposal is not an essay contest and not a promise that you will work heroically for twelve weeks. It is a plan that helps mentors decide whether you understand the problem, can inspect the codebase, can work within the community and have a realistic route to a useful result. It should be specific enough to evaluate and honest about what remains unknown.

The technical content matters more than decorative confidence. A mentor reading the proposal should be able to answer: What problem are you solving? What is the current behaviour and where is the evidence? What will exist at the end that does not exist now? How will we know it works? What could prevent completion, and what will you do then? What are you not attempting?

The official [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) provides the deadlines you must respect. As checked on 28 December 2026:

- Accepted mentoring organisations are announced **18 February 2027 at 18:00 UTC**.
- Contributor discussions run **18 February–14 March 2027**.
- The contributor application period opens **15 March 2027 at 18:00 UTC** and closes **30 March 2027 at 18:00 UTC**.
- Organisation administrators' proposal rankings are due **20 April 2027 at 18:00 UTC**.
- Accepted contributor projects are announced **29 April 2027 at 18:00 UTC**.
- Community bonding runs **29 April–23 May 2027**, and coding begins **24 May 2027**.
- For standard 12-week projects, midterm evaluations run around **5–9 July 2027** and final work products are due in the **16–23 August 2027** window. Extended timelines can continue to **1 November 2027**.

Dates and evaluation windows can change, and individual organisations may set earlier internal deadlines for feedback or proposal drafts. Read the live timeline and the organisation's own instructions immediately before acting. On 28 December 2026 the accepted 2027 organisation list has not been published. If you are drafting from a historical project idea, label it `historical idea — 2027 scope and participation unconfirmed` and do not claim that a mentor has confirmed the work for 2027.

The [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) describes project sizes of approximately **90 hours (Small)**, **175 hours (Medium)** and **350 hours (Large)**. The general timing says roughly 75% of projects are 12 weeks, while project lengths can range from 8 to 22 weeks; start dates are fixed and end dates can be extended up to 22 weeks if the mentor and contributor agree. Read the specific project size, expected hours and evaluation schedule instead of forcing every idea into a 12-week template.

## 2. Build the proposal contract

A complete proposal outline should make each section useful on its own. Use the following structure as a starting point, then follow any organisation template that is more specific.

| Section | What it must communicate | Evidence or check | Common failure |
| --- | --- | --- | --- |
| Title and summary | Project, problem and proposed outcome in a few clear sentences | A reader can state what will change | Marketing language with no technical claim |
| Organisation and project context | Why this community and idea fit your preparation | Official project page, repository, contributor guide, checked date | Prestige-based choice or archived idea treated as confirmed |
| Problem and users | Who experiences the problem and why it matters | Issue, documentation gap, reproducible behaviour or maintainer discussion | "Improve the platform" with no affected workflow |
| Current state and prior work | Existing architecture, constraints, related issues/PRs and prior attempts | Pinned commit SHA, file/symbol references, tests and links | Repeating the idea page without inspecting code |
| Goals and non-goals | Observable outcomes and explicit exclusions | Each goal maps to a deliverable; non-goals constrain scope | Endless wish list with no boundaries |
| Proposed design and interfaces | Components, data flow, API/CLI changes, compatibility, security and migration considerations | Diagrams, interfaces, tests or prototype notes | Solution before understanding the problem |
| Implementation plan | Sequence of work and review points | Milestones with dependencies and fallback | "Code week 1–10" with no validation or integration |
| Testing and evaluation | How correctness, quality and success will be measured | Test strategy, baseline, expected outputs and limitations | "We will test it" with no acceptance evidence |
| Risks and fallbacks | What may go wrong and what you will do | Risk register with triggers and reduced-scope options | Unmentioned assumptions and no plan for delays |
| Availability and communication | Realistic time availability, timezone, check-in rhythm and study/work constraints | Honest weekly capacity | Pretending to be available full-time around another job or degree |
| Relevant experience and references | Evidence-backed preparation and sources | Links to actual work, tests, explanations and prior investigation | Unverifiable claims or copied achievements |
| Authorship and AI statement | How the proposal was authored and whether any permitted tools were used | Current organisation policy, official AI guidance and disclosure requirements | Hidden AI use, generated prose or policy violation |

A lightweight outline can look like this:

```markdown
# Proposal outline — [project idea]

## 1. Summary
- Problem:
- Proposed outcome:
- Project size / duration evidence:

## 2. Current state
- Repository snapshot: URL, branch, commit SHA, checked date
- Relevant files and symbols:
- Existing tests and documentation:
- Prior issues, discussions or PRs:

## 3. Goals and non-goals
- Goals:
- Non-goals:

## 4. Proposed design
- Components / interfaces / data flow:
- Compatibility and security constraints:
- Open design questions:

## 5. Milestones and evaluation
- M1:
  - Outcome:
  - Acceptance evidence:
  - Dependencies:
  - Fallback:

## 6. Risks and fallbacks
- Risk | Likelihood | Impact | Trigger | Mitigation | Fallback

## 7. Availability, references and policy
- Weekly availability:
- References with checked dates:
- Organisation AI / authorship policy:
- AI-use record (if permitted):
```

The outline is a scaffold. Write bullet points, measurements and questions first, then turn the approved outline into clear prose in your own words. Do not pad the proposal with generic statements about being passionate; show the engineering.

## 3. Turn goals into milestones and evaluation evidence

A milestone is not just a date. Each milestone should combine an outcome, a set of tasks, acceptance evidence, dependencies and a fallback. A useful test is: could a reviewer inspect the repository or report at the end of the milestone and decide whether it is complete?

Use a consistent format:

```text
M2 — Minimal parser diagnostics slice
Outcome: CLI reports one syntax error with file, line and column through the existing formatter.
Tasks: Add interface, wire the diagnostic path, add focused unit tests, update CLI help.
Acceptance evidence: two focused tests pass; manual command output for valid and invalid input; docs snippet updated.
Dependencies: M1 repository setup and agreed error shape; maintainer confirmation of message wording.
Risks / fallback: If the shared error type is unavailable, keep the diagnostic inside the parser module and document the temporary boundary.
```

For a standard 12-week project, an illustrative milestone rhythm based on the official 2027 timeline is shown below. Adjust it to the actual project duration and the organisation's evaluation rules. This table is a planning example, not a promise that every project follows these exact week boundaries.

| Phase | Illustrative 2027 window | Outcome | Evidence and checkpoint |
| --- | --- | --- | --- |
| Community bonding | 29 April–23 May | Environment reproducible, interfaces agreed, baseline recorded, milestones refined with mentor | Setup notes, baseline command output, agreed milestone/check-in note |
| M1 — foundation | Coding weeks 1–2 (from 24 May) | Small end-to-end vertical slice for the highest-risk path | Focused test, manual demo, design note updated |
| M2 — core slice | Weeks 3–4 | First functional slice integrated with existing code paths | Tests for normal and failure cases, diff review |
| M3 — breadth and compatibility | Weeks 5–6 | Remaining core behaviour, compatibility and edge cases | Test matrix, documentation notes, risk review |
| Midterm checkpoint | Midterm window 5–9 July for standard 12-week projects | Demonstrable core outcome and updated plan for the second half | Midterm report, evidence links, revised risks |
| M4 — integration and hard cases | Weeks 7–8 | Integration complete, edge cases and performance/security concerns addressed | Integration tests, benchmark or compatibility evidence |
| M5 — documentation and polish | Weeks 9–10 | User/maintainer documentation and migration notes complete | Docs build/preview, review feedback addressed |
| M6 — final validation and buffer | Weeks 11–12 and final window | Remaining review feedback fixed, full validation run, final report ready | Full check output, final diff/report, residual risks |

A 12-week project will not have twelve weeks of uninterrupted feature implementation. Community bonding, design review, tests, documentation, integration, mentor feedback and final evaluation all consume time. Reserve explicit buffer rather than assuming every task finishes perfectly on the first attempt; a typical planning starting point is a meaningful buffer such as **15–20% of total time**, with more for unfamiliar codebases, migrations or external dependencies. The percentage is a planning heuristic, not an official GSoC rule.

A milestone table with CSV-like columns can make dependencies visible:

```csv
milestone,window,outcome,acceptance_evidence,dependencies,risks_fallback
M1,weeks 1-2,vertical slice through existing CLI,one focused test passing and manual output captured,reproducible environment; agreed component boundary,if interface unclear limit to existing module and document question
M2,weeks 3-4,core behaviour integrated,mode tests plus compatibility check,reviewed M1 design,if upstream dependency slips implement pure function behind adapter
Midterm,official window,demonstrable core slice and revised plan,evidence links and updated risk register,M1-M2 complete,reduce stretch scope and protect essential tests
Final,official window,validated deliverable and report,full check output and residual risk list,all essential milestones,drop stretch goals and document known limitations
```

### Estimating honestly

Estimate by deliverable and uncertainty, not wishful daily-hour arithmetic. For each milestone, include likely familiarisation, design, implementation, tests, documentation, review latency and integration. Break work down until tasks are a few days or less and record assumptions beside estimates. If the task is research or an unknown codebase, state a range and the question that would reduce uncertainty.

The official FAQ says contributors are expected to work independently and communicate with mentors; your proposal should show a realistic availability plan rather than claim unlimited responsiveness. If you have limited hours during examinations or work, say so and explain how the schedule protects essential scope. Honest constraints are more credible than an overcommitted plan.

## 4. Risks, evaluation evidence and authorship

### Risk register

List risks before they become emergencies. For each risk, record what would trigger action and what you would do if it happens:

| Risk | Likelihood | Impact | Early trigger | Mitigation | Fallback |
| --- | --- | --- | --- | --- | --- |
| Relevant code path changes before coding begins | Medium | High | Rebase reveals incompatible changes | Monitor upstream after accepted projects | Re-confirm design and narrow to stable interfaces |
| Test environment differs from CI or cannot reproduce | High | Medium | Dependency or service mismatch | Write setup notes during bonding and use fixtures | Provide deterministic harness and document blocked checks |
| Scope requires more features than expected | Medium | High | Milestone M2 estimate exceeds budget | Prototype early and agree cut line with mentor | Keep essential slice, move extras to non-goals/stretch |
| Mentor feedback is delayed | Medium | Medium | Review waits past checkpoint | Use small reviewable increments and continue independent work | Continue tests/docs and protect buffer |
| AI tool policy differs from assumptions | Low | High | Policy update or unclear guidance | Read organisation policy before drafting and record it | Stop using tool, rewrite in own words, seek clarification |

### Evaluation evidence

For every goal, state how success will be observed. "Improve performance" is not measurable until you identify the affected workload, environment, baseline, target and measurement method. "Add validation" is not measurable until you state inputs, accepted and rejected cases, error behaviour and tests. "Improve documentation" is stronger with a specific user task, examples and a review check.

A proposal can include:

- **Correctness evidence:** unit, integration, regression and edge-case tests; expected outputs; contract checks.
- **Performance evidence:** baseline procedure, dataset, environment, metric, variance and target, with a benchmark replicating it.
- **Compatibility evidence:** supported versions, platforms, dependency boundaries, migration notes and fallback behaviour.
- **Quality evidence:** lint, type, build and documentation checks documented by the project.
- **Usability or accessibility evidence:** a concrete workflow or checklist when relevant.
- **Limitations:** what will not be evaluated and residual uncertainty.

Do not promise a benchmark improvement before measuring, and do not invent acceptance criteria that contradict maintainers. If the success measure is unclear, make it a question for the community during discussion.

### Authorship and AI policy

The official [GSoC 2027 AI guidance](https://developers.google.com/open-source/gsoc/resources/ai_guidance.md.txt) states that each organisation can set its own AI policy, which should be available on its GSoC page and in its documentation. Some organisations do not allow any AI use, including in writing proposals; others disallow LLM-generated code in their codebase. The [FAQ](https://developers.google.com/open-source/gsoc/faq) warns that using AI to write a GSoC proposal could result in rejection depending on the organisation's guidance and requires your proposal to be your original work. Contributors remain responsible for understanding and testing everything they submit.

For your proposal:

- Record the organisation's current AI and authorship policy with a checked date before drafting or using any tool.
- If the policy forbids AI for proposals, do not use generated text as a starting draft, rewrite it "in your own style" or paste it as your own. Write the proposal yourself.
- If a tool is allowed, use it only within the stated limits, verify every fact and command and follow disclosure rules. Keep a short record of actual use.
- Do not fabricate mentor feedback, maintainer approval, prior contributions, eligibility status, benchmark results or past interactions.
- Do not submit a generated proposal as original work or ask a mentor to write your proposal for you. The outline is your engineering scaffold; the final narrative must be your own.

The [GSoC Student Guide](https://google.github.io/gsocguides/student/) and [GSoC resources](https://developers.google.com/open-source/gsoc/resources) provide additional guidance on proposals and contributor expectations. Follow the specific organisation's instructions where they are more detailed.

## 5. Common mistakes and debugging

- **Treating the idea page as a specification.** Add repository evidence, constraints, prior work and open questions.
- **All-coding schedules.** Leave room for bonding, design review, tests, documentation, integration, feedback and evaluation.
- **No non-goals.** Without boundaries, optional ideas expand until essential work is at risk.
- **Vague deliverables.** Use observable acceptance evidence and exact commands or artefacts.
- **Fake precision.** A confident single-number estimate for an uninvestigated task is less useful than a range, assumptions and a question.
- **Ignoring dependency and review latency.** A PR review is not instantaneous; design decisions may need maintainer agreement.
- **Hiding weaknesses or uncertainty.** Mentors need honest current-state analysis, not a performance.
- **Ignoring AI/authorship policy.** A polished but prohibited or poorly understood proposal damages trust.
- **Fabricated experience or endorsement.** Never cite an approval, conversation or contribution that did not happen.

**Debugging challenge:** A plan allocates ten weeks to implementation, has no time for tests, documentation, mentor feedback or integration, and lists five features as equally essential. Rebuild it into a safer outline. Decide which features are essential for a useful first release, which are stretch, where reviews and validation occur, how much buffer you need and what you will cut first if a dependency slips. Explain why the revised plan is more credible even though it promises fewer features.

**Checkpoint:** Confirm that every goal has acceptance evidence, every milestone has dependencies and a fallback, the schedule includes realistic non-coding work and buffer, the risk register has triggers and mitigations, and the organisation's authorship and AI policy is recorded and respected.

## 6. Practical task: build the proposal outline and milestone plan

### Step 1 — Select one idea and record its status

Use the project idea analysis from Day 4, or select a fresh idea only after repeating the repository snapshot work. Record the idea URL, repository URL, commit SHA and checked date. Label the idea `historical idea — 2027 scope and participation unconfirmed` unless the official 2027 organisation list has been published and verified.

### Step 2 — Gather the organisation's proposal rules

Check the organisation's current or historical GSoC page, contributor guide, proposal template, contact guidance and AI/authorship policy. Record source URLs, checked dates, internal deadlines, required headings, review process and any restrictions. If the 2027 list is not published, state clearly which rules come from a prior year and must be re-checked.

### Step 3 — Draft the outline skeleton

Create `gsoc-discovery/proposal-outline.md` using the sections in Section 2. Populate it with evidence-backed bullets: problem, current state, goals, non-goals, proposed design, interfaces, validation, risks, references and realistic availability. Keep it as a skeleton, not polished submission text. Mark assumptions and open design questions.

### Step 4 — Build the milestone and risk tables

Create `gsoc-discovery/proposal-milestones.csv` with at least six milestones, including checkpoint(s) for community bonding and the official evaluation windows. Each row records outcome, tasks, acceptance evidence, dependencies, risks and fallback. Add a schedule that includes implementation, tests, documentation, integration, review checkpoints and explicit buffer. In the proposal outline, add a risk register with at least four project-specific risks, early triggers, mitigations and fallbacks.

### Step 5 — Complete the independent challenge and review

Rewrite the weak ten-week plan from the debugging challenge in your own words. Apply the same scrutiny to your proposal: replace vague goals with measurable evidence, cut stretch work from the essential path, identify the first vertical slice and check that dependencies are realistic. Run a policy review: confirm the organisation's AI/authorship rule and make sure you can write the final proposal yourself. Do not claim that a mentor reviewed or approved the outline unless you have a verifiable interaction.

**Checkpoint:** Confirm that `proposal-outline.md` and `proposal-milestones.csv` exist; every goal maps to acceptance evidence; at least six milestones include dependencies and fallbacks; the schedule has buffer; the risk register has a trigger and mitigation per risk; and the proposal contains no fabricated claims or prohibited generated application text.

## Acceptance criteria

- [ ] The outline is grounded in a real project idea and pinned repository snapshot with honest 2027 status.
- [ ] Problem, current state, goals, non-goals, technical approach, interfaces, testing and references are clearly separated.
- [ ] Every goal maps to observable acceptance evidence and a measurable evaluation approach where relevant.
- [ ] At least six milestones include outcomes, acceptance evidence, dependencies, risks and fallbacks.
- [ ] The schedule includes community bonding, review checkpoints, validation, documentation, integration and explicit buffer.
- [ ] The risk register contains triggers, mitigations and fallbacks, and essential scope is separated from stretch scope.
- [ ] The organisation's AI and authorship policy is recorded with a checked date, and the final prose is the learner's own work.
- [ ] No fabricated mentor feedback, approval, benchmark, contribution or eligibility claim appears.

## Deliverables

- `gsoc-discovery/proposal-outline.md` — structured proposal skeleton with problem, current state, goals/non-goals, design, validation, risks, references, availability and policy notes.
- `gsoc-discovery/proposal-milestones.csv` — milestone plan with windows, outcomes, acceptance evidence, dependencies and fallbacks.
- Risk register and independent-challenge rewrite included in the outline or a clearly linked section.

## Assigned lecture and learning resources

- [GSoC Student Guide](https://google.github.io/gsocguides/student/) — proposal structure, timeline planning and contributor preparation.
- [Finding the Right Project](https://google.github.io/gsocguides/student/finding-the-right-project) — comparing project ideas and assessing scope.
- [Mentor Guide: Making an Ideas Page](https://google.github.io/gsocguides/mentor/making-your-ideas-page) — what a well-scoped project idea communicates to contributors.
- [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) — project sizes, durations, proposal expectations, feedback and AI guidance.
- [GSoC 2027 AI guidance](https://developers.google.com/open-source/gsoc/resources/ai_guidance.md.txt) — organisation-specific AI rules, validation and authorship responsibilities.
- [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) — official UTC deadlines, bonding, midterm and final evaluation windows.
- [GSoC 2027 announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html) — 2027 programme context and preparation links.
- [GSoC resources](https://developers.google.com/open-source/gsoc/resources) — official contributor and mentor resources.
- [GitHub: About issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues) — tracking evidence, constraints and prior work.

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Each organisation's current proposal guide and AI policy take precedence for that community's expectations. Re-check time-sensitive information immediately before acting.

## Evidence to submit

- `gsoc-discovery/proposal-outline.md` and `gsoc-discovery/proposal-milestones.csv`.
- Source URLs and checked dates for the project idea, proposal rules and AI policy.
- A short evidence log: observed fact, source/evidence, interpretation and unresolved question.
- One next action with a deadline, such as sending a focused scope question when the community's timing permits.

## Reflection

1. Which milestone is riskiest, and how does its vertical slice or fallback reduce that risk?
2. Which promise in your first draft was actually a stretch goal disguised as a requirement?
3. How would your plan change if you discovered during community bonding that the project is 175 hours or 350 hours rather than the duration you assumed?
