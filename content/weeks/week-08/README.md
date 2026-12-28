# GSoC Academy — Week 8: Understanding an Unfamiliar Codebase

Seven 90-minute sessions focused on investigating a real, maintained Python open-source project before changing it. The single case study throughout the week is [`encode/httpx`](https://github.com/encode/httpx).

## Outcome

Given an unfamiliar open-source repository, produce a defensible, reproducible codebase investigation dossier: what the project does, how it is structured, how a concrete behaviour executes, how dependencies/build/tests and CI fit together, how to reproduce or debug a behaviour, and where a responsible newcomer investigation could begin.

## Weekly rhythm

Each day has three activities totaling 90 minutes: a 30-minute lesson, a 45-minute exercise and a 15-minute review. Day 7 also includes the separate 15-minute Week 8 assessment. The lesson is the shared reading for all three activities.

## Prerequisites

- Git/GitHub workflow from Weeks 1–3.
- Practical Python, testing and debugging from Weeks 4–5.
- HTTP/API and backend concepts from Weeks 6–7.
- Ability to run commands in a terminal and edit Markdown evidence files.
- The shared case-study repository `encode/httpx`; record the commit SHA you inspect.

## Important rules

- Do not start by rewriting code or choosing an issue only because it says `good first issue`.
- Read the README, licence, contribution guide, PR template, project metadata, tests and CI before drawing conclusions about health.
- Record the repository URL, branch, commit SHA and date so another learner can reproduce your observations.
- Label observed facts, inferences and open questions separately. Never fabricate a defect, maintainer approval or live issue availability.
- Do not include tokens, cookies, `.env` contents or personal data in evidence files.

## Pack contents

- Seven detailed lessons (`day-01.md` through `day-07.md`) with learning objectives, terminology, 90-minute plans, HTTPX examples, debugging challenges, practical tasks, acceptance criteria, deliverables and verified resources.
- `investigation-report-template.md` for the integrated dossier.
- A 21-question scenario-based quiz (`quiz-week-08.json`) with explanations, 1 point per question and a 70% pass threshold.
- `revision.md` for concise revision and `resources.md` for curated official references.
- `week.json` metadata preserving the canonical 7 days, 22 activity IDs, 90-minute daily structure and quiz path.

## Evidence deliverables

By the end of the week you should have a completed `investigation/` workspace containing `report.md`, `architecture-map.md`, `execution-trace.md`, `environment.md`, `test-map.md`, `bug-investigation.md`, `contribution-hypothesis.md`, `commands-run.md` and reproducible evidence probes/outputs under `evidence/`.
