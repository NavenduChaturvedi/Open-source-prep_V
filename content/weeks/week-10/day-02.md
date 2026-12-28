# Week 10, Day 2 — Readiness audit: map skills to evidence and close the gaps

**Global day:** 65  
**Session target:** 90 minutes  
**Goal:** Turn broad confidence or anxiety into an evidence-based skills inventory and a realistic preparation plan.

## Learning objectives

By the end of this session, you can:

- Translate vague statements such as "I know Python" or "I am good at testing" into observable evidence and honest limits.
- Build a skills inventory covering technical, open-source and communication evidence.
- Derive project requirements from an actual project idea page, repository and contribution guide rather than from assumptions.
- Classify gaps as blockers, high priority, useful or optional, and choose at most three high-priority gaps for a 14-day plan.
- Reuse Weeks 1–9 deliverables as evidence only after inspecting what each artifact actually demonstrates.
- Write measurable outputs and proof of completion instead of vague goals.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the readiness-audit model, evidence standards, gap classification and worked examples. |
| Exercise | 45 | Build the skills matrix, inspect Weeks 1–9 evidence and write a 14-day gap-closing plan. |
| Review | 15 | Check the independent challenge, verify evidence links and complete the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Readiness audit:** a structured comparison between the skills a chosen project requires and the evidence you can currently show. It is not a personality test and not a prediction of selection.
- **Evidence artifact:** a concrete file, repository link, commit SHA, test output, explanation or dated record that demonstrates what you can do.
- **Familiarity:** recognition or limited use of a concept, usually with guidance.
- **Independent ability:** you can apply the skill, debug common failures and explain trade-offs without step-by-step instructions.
- **Hard prerequisite:** a requirement the project expects you to use immediately and that cannot realistically be learned in the available preparation time.
- **Learnable gap:** a missing skill that can be closed before coding or during early project work with a realistic plan.
- **Gap classification:** prioritising gaps as `blocker`, `high priority`, `useful` or `optional`.
- **Proof of completion:** an observable output that shows a planned gap-closing action was completed, such as a passing test, a documented reproduction or a reviewed explanation.

## 1. The engineering context

A readiness audit is not a personality test or a score that predicts selection. It compares what a real project requires with evidence you can show today: code you wrote or modified, tests you designed, documentation you improved, issue investigations you completed, communication you can demonstrate and work you sustained without someone walking you through every step.

"I know Python" is a claim. Evidence could be a small command-line tool, a readable pull request, tests that cover a real failure and an explanation of why the implementation works. "I know pytest" is a claim. Evidence could be a failing regression test, a fixture you scoped correctly, a flaky test you isolated or a network dependency you replaced with a deterministic boundary.

The audit also has a psychological purpose. Confidence without evidence leads to overpromising in a proposal; anxiety without a plan leads to paralysis. Once the audit is written down, you can see exactly which gaps matter for a chosen project and which can wait. The goal is not to look impressive. It is to be accurate, then close the few gaps that change your ability to contribute.

Use Weeks 1–9 deliverables as candidate evidence, but inspect them rather than awarding yourself credit automatically. A Week 8 investigation report may show that you can map a repository, trace a call path and explain a test suite. A Week 9 contribution dossier may show that you can triage an issue, write a regression test, make a focused change and review a diff. If the deliverable is incomplete, invented or copied, it is not strong evidence. Read it and decide what it actually demonstrates.

## 2. Evidence categories and quality

Use at least three categories so the inventory does not reduce readiness to programming syntax:

- **Technical evidence:** language fundamentals, data structures, debugging, tests, Git, APIs, databases, build tools and project-specific libraries.
- **Open-source evidence:** reading unfamiliar code, following contribution policy, investigating issues, making or reviewing small changes, responding to review and improving documentation.
- **Communication evidence:** concise questions, progress updates, scope negotiation, explaining trade-offs, writing reproducible steps and respecting community channels.

For each skill, record what level you can show, the evidence, recency and limitations. A useful scale is:

| Level | What it means | Example evidence |
| --- | --- | --- |
| Familiar | You recognise the concept and can follow an example with guidance. | Notes explaining basic syntax or a guided tutorial exercise. |
| Independent | You can use the skill on a small task without step-by-step help. | A tested feature, a script, a test suite or a clean bug fix. |
| Debug and explain | You can diagnose failures, explain trade-offs and adapt the skill in a new context. | An investigation dossier, a regression test plus fix, a review response with evidence. |

Strong evidence usually has an artifact, a link or path, a commit SHA or test output, a short explanation and a date. A certificate or course completion may show exposure, but it does not show that you can debug a real codebase. Keep the evidence honest and specific.

## 3. Deriving requirements from a real project

Your skills matrix becomes useful only when compared with actual project requirements. Use the current [GSoC Student Guide](https://google.github.io/gsocguides/student/) and [Finding the Right Project](https://google.github.io/gsocguides/student/finding-the-right-project) to guide your research. On 28 December 2026 the official 2027 accepted organisation list has not yet been published; the timeline lists **18 February 2027 at 18:00 UTC** for the announcement. Until then, use the [GSoC archive](https://summerofcode.withgoogle.com/archive/) and [2026 organisations](https://summerofcode.withgoogle.com/programs/2026/organizations) as historical research leads only. Label every such organisation `historical lead — 2027 unconfirmed`.

For one target project or project family, inspect its actual idea page, source repository, tests and contributor guide. Extract requirements such as:

- languages, frameworks and libraries used in the relevant subsystem;
- algorithms, data structures or domain concepts;
- testing and debugging expectations;
- API, CLI, data format or database work;
- build system, packaging and developer tooling;
- documentation and communication expectations;
- project-specific contribution rules and AI policy.

Do not rely only on the technology names in a project title. A Python project may still require knowledge of asynchronous programming, binary protocols, databases, a plugin system or a large existing architecture. Record the source of each requirement and the date you inspected it. If the requirement is inferred from the description rather than explicitly stated, label it as an inference.

A practical matrix might look like this:

```csv
skill,required_level,evidence,confidence,gap_type,next_action,proof_of_completion,deadline
"Python testing","write and debug focused tests","Week 5 lab; Week 9 regression test",medium,"high priority","Add edge-case tests and a fixture example to the chosen project lab","Two new tests passing locally with documented commands",2027-01-10
"Git history and diffs","clean branch and reviewable commits","Week 9 contribution dossier",medium,"useful","Practise splitting a messy change into two focused commits","A two-commit feature branch with clean diff-check output",2027-01-12
"Project-specific async API","read and explain relevant subsystem","No inspected artifact yet",low,"high priority","Read three modules and trace one async call path","A one-page trace with file and symbol references",2027-01-14
```

The row format is less important than the reasoning. Each gap should connect to an actual requirement, a realistic action and observable proof.

## 4. Classify gaps and build a 14-day plan

Not every gap deserves attention right now. Classify each one:

- **Blocker:** a hard prerequisite you cannot meet in the available preparation time. This may mean the project is a poor fit for now, not that you are incapable.
- **High priority:** a gap that prevents you from doing the smallest useful work on the chosen project and can be closed with focused practice.
- **Useful:** something that would improve quality or speed but is not required for the first contribution.
- **Optional:** interesting, low-impact for this project and safe to defer.

Choose **no more than three high-priority gaps** for the next 14 days. For each, define a measurable output and a completion date. "Get better at Python" is not measurable. "Read and trace the request path in the target repository and write a one-page call trace with file/symbol references, checked by running the focused test" is measurable. "Improve writing" is vague. "Revise the community introduction impulse from two paragraphs to fewer than 120 words, include one precise technical observation and show it to a peer for clarity feedback" is observable.

Keep the plan realistic around your available time. If you work or study full time, do not pretend you have six uninterrupted hours each day. A plan you can actually follow is more valuable than an optimistic one that collapses in a week. Remember that the official FAQ says GSoC projects are scoped for approximately 90, 175 or 350 hours and that regular contributors may not fit the beginner definition. Honest self-assessment is part of responsible planning.

## 5. Common mistakes and debugging

- **Listing every technology you have ever installed.** Group skills by what you can demonstrate for the target project.
- **Treating a tutorial as proof of independent ability.** A copied tutorial shows exposure; a modified project with tests and explanation shows more.
- **Hiding limitations.** Unstated gaps produce unrealistic promises and confuse mentors. State what still needs help.
- **Using a generic matrix with no target.** Requirements should come from real project documentation and code, not a generic job description.
- **Confusing a hard prerequisite with a learnable gap.** If the core requirement is far beyond current evidence, compare better-fit projects instead of pretending expertise.
- **Setting vague goals.** Replace "learn async" with a concrete artifact, command and proof standard.
- **Automatic credit for academy deliverables.** Inspect each artifact; if it is missing, simulated without being labelled or incomplete, downgrade the evidence.
- **Fabricating confidence or achievements.** Never claim an interaction, commit, review or skill level that did not happen. Fix the evidence or lower the claim.

## 6. Practical task: build the readiness matrix and 14-day plan

### Step 1 — Inventory your evidence

Create `gsoc-discovery/skills-inventory.md`. Review your actual Weeks 1–9 deliverables and other work. For each skill, record the evidence path or link, the level, the date and at least one honest limitation. Do not award credit merely because a lesson was completed.

### Step 2 — Derive requirements from a target project

Choose one target project or project family using a real project page or historical archive entry. Inspect its idea description, repository, tests and contribution guide. Record the source URLs and mark the project `historical lead — 2027 unconfirmed` if the 2027 organisation list has not yet been published. Extract a requirements table.

### Step 3 — Compare and classify gaps

Map each requirement to your evidence. Mark it `ready now`, `learnable before coding`, `needs substantial mentoring` or `blocker`. Assign gap categories of blocker, high priority, useful or optional. Explicitly note which requirements lack enough information to judge.

### Step 4 — Select three high-priority gaps and write the plan

Choose at most three gaps for the next 14 days. For each, define the next action, the exact proof of completion, the deadline and the first checkpoint. Optionally save the matrix as `gsoc-discovery/readiness-matrix.csv` with columns for skill, requirement source, current evidence, level, gap type, action, completion proof and deadline.

### Step 5 — Complete the independent challenge

Review the statement "I am an expert in testing because I have run pytest many times." Replace the label with observable evidence: can you design a failing regression test, explain fixture scope, isolate a network dependency, diagnose a flaky test and review someone else's test? Reclassify the skill honestly and add one action that would strengthen the evidence if it is weak.

**Checkpoint:** Confirm that every claimed strength has evidence or is marked unverified, every requirement has a source, the plan contains no more than three high-priority gaps, each action has observable proof and the plan fits your actual available time. Do not include private eligibility evidence or fabricated achievements.

## Acceptance criteria

- Strong claims in the inventory link to real artifacts or are clearly marked unverified.
- Requirements come from a real project's documentation, code and contribution guidance, with sources and dates.
- Hard prerequisites and learnable gaps are distinguished, and at least one blocker or uncertainty is recorded honestly if present.
- The 14-day plan has at most three high-priority gaps and each has a measurable output, deadline and proof of completion.
- Weeks 1–9 deliverables are used only after inspecting what they actually demonstrate.

## Deliverables

- `gsoc-discovery/skills-inventory.md` including the evidence-backed skills matrix and limitation notes.
- A clear requirements-to-skills comparison for one target project or project family.
- A 14-day gap-closing plan with measurable outputs and proof of completion.
- Optional `gsoc-discovery/readiness-matrix.csv` for structured tracking.

## Assigned lecture and learning resources

- [GSoC Student Guide](https://google.github.io/gsocguides/student/) — contributor preparation, skills and proposal guidance.
- [Finding the Right Project](https://google.github.io/gsocguides/student/finding-the-right-project) — comparing project ideas and assessing fit.
- [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) — eligibility, beginner definition, project time commitments and AI guidance.
- [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) — official dates and UTC deadlines.
- [GSoC 2027 announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html) — programme overview and contributor preparation links.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — practical open-source contribution context.
- [pytest documentation](https://docs.pytest.org/en/stable/) — testing reference for evidence-backed test skills.

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Organisation-specific guidance takes precedence for that community's project and communication expectations. Re-check time-sensitive information immediately before acting.

## Evidence to submit

- The completed `gsoc-discovery/skills-inventory.md` and optional readiness CSV.
- Source URLs and the date checked for the target project requirements.
- A short evidence log: observed fact, source/evidence, interpretation and unresolved question.
- One next action with a deadline.

## Reflection

1. Which claimed skill had weaker evidence than you expected?
2. Which gap is most likely to change your ability to contribute in the next two weeks?
3. What would you remove from your plan if your available time were cut in half?
