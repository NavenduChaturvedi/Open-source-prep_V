# Day 7 — Capstone: assess a real open-source project

## Learning targets
Use the week's skills to produce a grounded repository dossier and a sensible first-contribution plan.

## Lecture (25 min)

### 1. The contributor's first hour
Do not immediately search for a `good first issue` and start coding. First understand:
- the project's purpose and users;
- the architecture at a high level;
- how to install and test it;
- contribution and communication norms;
- what maintainers currently need;
- whether the project is active and welcoming.

### 2. Contribution readiness
A good candidate issue has a clear problem, an agreed direction, a manageable scope, and no sign that someone else is already working on it. It should match the learner's current ability or have a realistic learning path.

### 3. Evidence over assumptions
Do not infer that:
- a repository is abandoned just because it has few commits;
- an issue is available because it has no assignee;
- an issue is easy because it has a beginner label;
- a project accepts contributions just because it is public;
- a PR will be merged because CI passes.

Record what you can verify and what remains unknown.

## Capstone (50 min)
Choose one real open-source repository in an area of interest. Prefer a project with:
- a clear license;
- a contributor guide;
- setup/test instructions;
- recent maintainer activity or a clear maintenance model;
- issues or discussions with enough context.

Complete `templates/repository-dossier.md`. Then select one issue or documentation gap and complete `templates/issue-assessment.md`.

## Independent reflection (10 min)
Write a short contribution plan:
- first thing to read;
- first command to run;
- smallest useful contribution;
- what evidence would prove the change works;
- what you would ask maintainers before proceeding.

## Exit check (5 min)
1. What are three signs that a repository is approachable?
2. What is one reason not to start work on an issue immediately?
3. What is the smallest useful next step for your selected project?

## Evidence
Submit the dossier, issue assessment, and contribution plan. Do not open a real PR unless the change is genuinely useful and follows the project's rules.

## Further reading
- GitHub Docs — Contributing to open source: https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source
- GitHub Docs — Best practices for repositories: https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

The contributor's first hour should be reconnaissance. Understand the project's purpose and users, identify its main technologies, read setup and contribution instructions, inspect recent changes, and learn how the community communicates. Then try the documented setup or tests. This tells you more than scrolling through a list of `good first issue` labels.

Assess contribution readiness with evidence: clear license, active or clearly maintained project, reproducible setup, tests, responsive communication, contribution guide, manageable issue scope and a fit with your current skills. No single signal is decisive. A small project can be healthy; a large project can be difficult to enter. An unassigned issue may already be under discussion. A green CI run does not guarantee a PR will be merged.

Separate facts from hypotheses in your dossier. “The latest release was tagged on date X” is a fact. “The project is abandoned” is a conclusion that needs stronger evidence. “No assignee is shown” is a fact; “nobody is working on it” is not.

## Worked example: reason before running

Compare two repositories in the same technical area. For each, record license, last release, recent maintainer commits, issue response patterns, contributor guide, test instructions and one plausible task. Give each criterion a confidence level and link the evidence. Do not create a fake numerical score that hides important uncertainty.

## Guided investigation

Complete the repository dossier and issue assessment templates. Select one candidate issue or documentation gap, check related PRs and discussions, identify the smallest next step, and draft a respectful question only if genuine ambiguity remains. Do not start implementation until the project context supports it.

## Common mistakes and how to recover

Do not pick a project only because it is popular or has a GSoC label. Do not assume a beginner label means trivial. Do not claim a project is inactive from one quiet week. Do not open a PR without understanding contribution policy.

## Why this matters in open-source engineering

The goal is to find a project where you can learn, communicate and contribute consistently. A well-researched project choice is more valuable than ten random PRs.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Contributing to Open Source — James Pearce / freeCodeCamp](https://www.youtube.com/watch?v=mklEhT_RLos)** — Watch 00:48:59–01:24:26 for project selection, first tasks and community discovery; 01:34:59 onward for codebase exploration and small contributions.
- **[Contributing to open source on GitHub](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source)** — Use this as the final checklist when assessing a real project.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
