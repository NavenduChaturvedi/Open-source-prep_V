# Day 3 — Issues, labels and project communication

## Learning targets
Read issues and discussions; identify a useful bug report; judge issue suitability; communicate clearly without creating noise.

## Lecture (25 min)

### 1. What is an issue?
An issue is a discussion and tracking record for a bug, feature request, task, or question. It is not necessarily a promise that the project will implement the request.

A useful bug report typically includes:
- expected behaviour;
- actual behaviour;
- exact steps to reproduce;
- environment/version details;
- a minimal example or relevant logs;
- screenshots only when they clarify the problem.

### 2. Labels are signals
Common labels include:
- `good first issue`: intended to be approachable for newcomers;
- `help wanted`: maintainers are inviting help;
- `bug`, `enhancement`, `documentation`, `question`;
- `blocked`, `needs-triage`, `in-progress`.

Labels are project-defined. A `good first issue` can still require substantial context or have become stale. Read the full discussion and current repository state.

### 3. Issue triage questions
Before choosing an issue, ask:
1. Is it still open and relevant?
2. Has someone already been assigned or started work?
3. Can I reproduce or understand it?
4. Is the expected behaviour clear?
5. Does the project accept external contributions in this area?
6. Is the scope small enough for my current skill?
7. Does the contribution guide say to comment before working?

### 4. Ask a good question
A good question is specific and shows prior investigation. Include what you tried, what you expected, what happened, and the smallest relevant evidence. Avoid “please solve this for me” messages.

Do not post the same question across multiple channels. Be patient; maintainers are volunteers or busy professionals.

## Demonstration (15 min)
Open the GitHub Docs repository's Issues page. Filter by `good first issue` or `help wanted`. Read the complete issue and its comments. Identify:
- problem statement;
- expected outcome;
- maintainer response;
- reproduction steps;
- scope and unknowns.

Do not claim the issue or start work yet.

## Guided practice (20 min)
Assess two issues from different repositories using the template in `templates/issue-assessment.md`. Give each a suitability rating:
- Ready to investigate
- Needs clarification
- Not suitable now

Justify the rating with evidence, not vibes.

## Independent challenge (15 min)
Draft a concise comment asking one meaningful clarification about an issue. Do not post it. Include the investigation you already performed and one focused question.

## Exit check (10 min)
1. Does `good first issue` guarantee an issue is easy?
2. Name four elements of a reproducible bug report.
3. Why should you check whether someone is already working on an issue?

## Evidence (5 min)
Save two issue assessments and one unposted clarification comment.

## Further reading
- GitHub Docs — Contributing to open source: https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source
- GitHub Docs — About issues: https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues
- GitHub Docs — About labels: https://docs.github.com/en/issues/using-labels-and-milestones-to-track-work/about-labels

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

An issue can report a bug, request a feature, ask a question, track a task or coordinate a discussion. Labels such as `good first issue`, `help wanted`, `bug` or `documentation` are metadata maintained by the project. They are signals, not guarantees that a task is available, easy or suitable for you.

A useful bug report includes expected behaviour, actual behaviour, reproduction steps, environment/version, logs or screenshots where appropriate, and the smallest reproducible example. A feature request should explain the problem and use case before prescribing an implementation. Good triage asks: is it reproducible? Is it already reported? Is it in scope? Is there a maintainer decision? Is someone already working on it? What is the smallest next question?

Communication is part of engineering. Before asking, search docs, issues, discussions and recent PRs. When you ask, provide context, what you tried, what happened, and a precise question. Be concise but not cryptic.

## Worked example: reason before running

Weak comment: “It doesn't work, please fix.” Strong report: “On version X, running command Y with input Z returns an empty list; I expected two entries. I reproduced this on Windows 11 and Python A.B. Here are the steps and minimal input.” The second report helps another person reproduce and investigate the problem.

## Guided investigation

Find three issues in one project: a bug report, a feature request and a discussion/question. Score each for clarity, reproduction/context, scope, existing activity and suitability. Check linked PRs before deciding an issue is unclaimed. Draft—but do not necessarily post—a focused clarification question.

## Common mistakes and how to recover

Do not comment “I want to work on this” and disappear. Do not ask maintainers to assign an issue unless project policy says that is how work is coordinated. Do not post screenshots containing tokens, private paths or personal information.

## Why this matters in open-source engineering

GSoC work is collaborative and asynchronous. Clear issue communication builds trust and helps maintainers assess whether a proposed contribution is aligned with project needs.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Contributing to Open Source — James Pearce / freeCodeCamp](https://www.youtube.com/watch?v=mklEhT_RLos)** — Watch approximately 00:48:59–01:09:40 for choosing projects and identifying a first task.
- **[GitHub Issues documentation](https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues)** — Learn issue anatomy, labels, assignments and discussion.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
