# Week 10, Day 4 — Project idea analysis: turn an idea page into engineering requirements

**Global day:** 67  
**Session target:** 90 minutes  
**Goal:** Evaluate a specific project idea, understand its codebase and convert its description into questions, risks and a feasible technical direction.

## 90-minute session plan

- 10 min — Recall the previous week and define today's question.
- 20 min — Read the official material and record source-backed notes.
- 25 min — Apply the concepts to a real organisation, project or programme rule.
- 25 min — Complete the practical task and capture evidence.
- 10 min — Write the checkpoint and update the readiness dossier.

## 1. The engineering context

A project idea is a starting brief, not a complete specification. The learner must understand the user problem, existing architecture, expected outcome, constraints, tests, interfaces and what “done” means. A proposal that repeats the idea page in polished language does not demonstrate engineering understanding. The strongest preparation is to inspect the repository, identify the relevant subsystem and explain a plausible approach with evidence and open questions.

## 2. Concepts to understand

- Problem statement, users, current behaviour and desired outcome.
- Scope and project size; deliverables versus implementation tasks.
- Repository reconnaissance, architecture paths and existing tests.
- Technical feasibility, dependencies, compatibility and security considerations.
- Assumptions, risks, unknowns and questions for maintainers.
- How to avoid proposing a solution before understanding the problem.

These are not vocabulary flashcards. For every concept, explain what decision it changes, what evidence would verify it and what mistake a beginner might make. When programme rules or dates are involved, use the official source linked below and record when you checked it. Community advice is useful context, but it does not override the official rules or a mentoring organisation's own instructions.

## 3. Guided practical work

Choose one project idea from a real organisation (historical if the 2027 list is not yet available). Read its idea page and link to the repository. Record the exact base commit SHA. Trace the relevant code path, inspect related tests and docs, identify current behaviour, and draft a requirements note with: user problem, goals, non-goals, deliverables, likely components, acceptance evidence, risks and questions. Do not invent mentor requirements or imply the idea is confirmed for 2027.

Work in a private preparation document. Do not publish personal eligibility documents, private contact details or confidential correspondence. Keep notes factual and distinguish verified facts from assumptions. If a 2027 organisation list or project idea has not yet been published, label the work as historical research rather than pretending the future list is known.

## 4. Independent challenge

The idea says “improve API performance”. Rewrite it into questions: which endpoint or workload, what baseline, what latency target, what correctness constraints, what dataset, what measurement method, and what regression tests? Explain why you cannot promise a percentage improvement before measuring.

## 5. Deliverable

**A project idea analysis brief with a repository map, requirements, proposed investigation, risks and at least five specific questions that would help clarify scope.**

## 6. Acceptance criteria

The brief is grounded in a real idea and pinned repository state; it separates facts from hypotheses; it contains measurable deliverables and questions rather than premature promises.

## 7. Common mistakes to avoid

- Treating a blog, social post or previous-year page as a replacement for current official rules.
- Assuming that selection is guaranteed by completing the academy, collecting stars or sending many messages.
- Claiming an issue, mentor conversation, contribution or PR outcome that did not happen.
- Writing a proposal before understanding the repository and community expectations.
- Making technical promises without a baseline, measurable acceptance criteria or realistic time estimate.
- Ignoring the organisation's AI-use, authorship, communication or contribution policies.
- Sharing sensitive personal documents in public channels.

## Assigned resources

- [https://google.github.io/gsocguides/student/finding-the-right-project](https://google.github.io/gsocguides/student/finding-the-right-project)
- [https://google.github.io/gsocguides/mentor/making-your-ideas-page](https://google.github.io/gsocguides/mentor/making-your-ideas-page)
- [https://developers.google.com/open-source/gsoc/resources/](https://developers.google.com/open-source/gsoc/resources/)
- [https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues)

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Organisation-specific guidance takes precedence for that community's project and communication expectations. Re-check time-sensitive information immediately before acting.

## Evidence to submit

- The day's deliverable.
- Source URLs and the date checked.
- A short evidence log: observed fact, source/evidence, interpretation and unresolved question.
- One next action with a deadline.

## Reflection

1. What did you verify rather than assume?
2. What evidence would convince a mentor or maintainer that you understand this project?
3. What is the next smallest useful action, even if GSoC selection does not happen?
