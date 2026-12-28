# GSoC Academy — Week 9: From Issue to Open-Source Contribution

Seven 90-minute sessions on evaluating issues, reproducing behaviour, writing regression tests, making a focused fix, validating it, preparing a pull request and responding to review. The case-study repository is [`encode/httpx`](https://github.com/encode/httpx).

## Main outcome

Complete one small, evidence-backed contribution dossier in the HTTPX context. You may use a real candidate only when current issue status, project policy and maintainer guidance support it; otherwise complete the clearly labelled local simulation. Do not force a public PR or fabricate maintainer feedback just to tick a box.

## Weekly rhythm

Each day has three activities totaling 90 minutes: a 30-minute lesson, a 45-minute exercise and a 15-minute review. Day 7 also includes the separate 15-minute Week 9 assessment. The lesson is the shared reading for all three activities.

## Prerequisites

- Weeks 1–3: Git/GitHub workflow.
- Weeks 4–7: Python, tests, debugging, APIs and backend systems.
- Week 8: a codebase investigation dossier for `encode/httpx`, including the verified snapshot commit.
- A working isolated Python environment for the lab/case-study work.

## Non-negotiable contribution etiquette

- Read the repository's current contribution guide, PR template and issue/discussion guidance first.
- Verify that an issue is still relevant, reproducible and not already handled; never assume a label means available work.
- If maintainers ask contributors to discuss first, do not skip straight to a feature PR.
- Do not create duplicate issues or duplicate PRs, and do not spam review pings.
- Ask a focused question with evidence when requirements or expected behaviour are ambiguous.
- Keep changes minimal, tests relevant and the diff free of unrelated refactoring or generated clutter.
- Never upload secrets, credentials, tokens, personal data or private logs.
- Treat review as collaboration; state alternatives, limitations and skipped/blocked checks honestly.
- Clearly label local simulation, simulated/peer review and unpublished drafts as what they are.

## Pack contents

- Seven detailed lessons (`day-01.md` through `day-07.md`) with learning objectives, terminology, 90-minute plans, HTTPX examples and controlled lab, debugging challenges, practical tasks, acceptance criteria, deliverables and verified resources.
- `issue-assessment-template.md`, `reproduction-template.md` and `pull-request-template.md` for the contribution artefacts.
- A 21-question scenario-based quiz (`quiz-week-09.json`) with explanations, 1 point per question and a 70% pass threshold.
- `revision.md` for concise revision and `resources.md` for curated official references.
- `week.json` metadata preserving the canonical 7 days, 22 activity IDs, 90-minute daily structure and quiz path.

## End-of-week deliverables

A complete `contribution/` dossier (`issue-assessment.md`, `reproduction.md`, `change-summary.md`, `test-evidence.md`, `pull-request.md`, `review.md`, `dossier.md`, `retrospective.md`), the controlled lab (or real-candidate patch and tests), and reproducible evidence under `contribution/evidence/`.
