# Week 10 Revision — GSoC 2027 Discovery and Application Readiness

## Programme model and 2027 timeline

- GSoC is a mentored open-source contribution programme, not an internship, employment pathway or recruitment guarantee. Its purpose is to bring new contributors into open-source communities.
- Two selection stages happen in order: mentoring organisations apply and are accepted, then potential contributors discuss ideas and apply to accepted organisations.
- Checked on 28 December 2026, the official 2027 timeline lists organisation applications 18 January–2 February, accepted organisations on 18 February at 18:00 UTC, contributor discussions 18 February–14 March, contributor applications 15–30 March (deadline 30 March at 18:00 UTC), proposal rankings due 20 April, accepted projects announced 29 April at 18:00 UTC, community bonding 29 April–23 May, coding beginning 24 May, standard midterm evaluations 5–9 July and final work products due 16–23 August. Extended timelines continue to 1 November 2027.
- Deadlines are published in UTC. Convert to your local timezone with a tool such as Python `zoneinfo`, record the conversion and re-check the official timeline before relying on any date.
- Before the official accepted list is published, label previous-year organisations as `historical lead — 2027 unconfirmed`. An organisation must apply and be accepted each year.

## Eligibility and privacy

- Use the current official FAQ, Programme Rules and How GSoC Works. Do not rely on old forums, social posts or guesses.
- Current FAQ categories include age at registration, work eligibility in country of residence, student or open-source beginner status, prior GSoC acceptance limit and non-embargoed residence. Requirements are strict and time-sensitive.
- "Beginner" has a current FAQ definition; regular contributors to an open-source project are not beginners. Read the exact wording.
- Project sizes are approximately 90, 175 or 350 hours; durations commonly 12 weeks but can range from 8 to 22 weeks. Do not assume every idea is a fixed 12-week project.
- Keep age, residence proof, identity documents and eligibility evidence private. Mark unresolved personal items `needs private verification`.

## Readiness audit

- Translate skills into observable evidence: artifacts, repository links, commit SHAs, test output, explanations and dates. A tutorial certificate shows exposure, not independent debugging ability.
- Use at least technical, open-source and communication evidence categories, with an honest limitation for each claimed strength.
- Derive requirements from a real project idea, repository, tests and contributor guide. Record whether each requirement is observed or inferred.
- Classify gaps as `blocker`, `high priority`, `useful` or `optional`. Choose at most three high-priority gaps for a 14-day plan with measurable outputs and proof of completion.
- Reusing Weeks 1–9 artefacts requires inspecting what each one actually demonstrates; completing a lesson is not automatic evidence.

## Organisation discovery

- Inspect 5–8 candidates from primary sources: website, repositories, docs, issue tracker, pull requests, communication channels and AI policy.
- Evaluate technical fit, idea clarity, codebase access, newcomer docs, community health, contact clarity, AI-policy clarity and personal interest.
- Separate organisation-level fit from project-level fit. A hard prerequisite or disqualifying risk must not be hidden inside an average score.
- Shortlist at most three communities with evidence, risks, unanswered questions and next actions. Refresh the matrix after the official 2027 list appears on 18 February and remove unaccepted candidates.
- Never contact mentors based on archive listings as though 2027 participation were confirmed.

## Project idea analysis

- Treat an idea page as a starting brief, not a complete specification. Extract the problem, current behaviour, desired outcome, deliverables, constraints, dependencies, non-goals and risks.
- Pin the repository URL, default branch, full commit SHA and inspection date. Build a focused repository map with files, symbols, tests and data flow.
- Separate observed facts, evidence-backed inferences and assumptions. Record setup limitations and blocked checks honestly.
- Convert vague goals such as "improve performance" or "add validation" into measurable questions about workload, baseline, correctness constraints, error behaviour, measurement method and acceptance evidence.
- Produce at least five specific, answerable questions for the community. Do not invent mentor feedback, approvals or 2027 confirmation.

## Community engagement and AI policy

- Audit the community's contribution guide, code of conduct, support channels, response norms and AI policy before drafting or sending anything.
- Use the channel the project specifies. Public channels usually preserve context; never use private social media such as LinkedIn to ask project questions. The official FAQ advises checking whether communities welcome early contact and verifying the current accepted list when relevant.
- A high-signal question shows what was read, the commit or issue inspected, what was observed and tried, and one precise answerable question. Keep introductions short and specific.
- Avoid mass copy-paste, repeated pings, tagging every maintainer, selection/eligibility questions and requests for a mentor to design or write the proposal.
- If no reply arrives after a day, continue independent work and respect community response norms. Send at most one polite follow-up in the same public channel after a reasonable wait.
- Official 2027 AI guidance says each organisation sets its own policy, available on its GSoC page and documentation. Some prohibit all AI use including proposal writing; others prohibit LLM-generated code. The FAQ warns AI-written proposals may be rejected. Contributors keep full responsibility, must understand and test code and must author their proposal.

## Proposal design

- A proposal is an engineering plan: problem and users, current state and prior work, goals and non-goals, design and interfaces, milestones, validation, risks and fallbacks, availability, references and policy notes.
- Each milestone has a demonstrable outcome, tasks, acceptance evidence, dependencies and fallback. Reserve explicit time for community bonding, design review, tests, documentation, integration, feedback and buffer (for example roughly 15–20% as a planning heuristic).
- Include a risk register with early triggers, mitigations and fallbacks. Separate essential scope from stretch scope and identify what will be dropped first if a dependency slips.
- Evaluation evidence must match the claim: tests for correctness, reproducible baseline and benchmark for performance, compatibility checks for migrations, and clear limitations.
- Follow the organisation's AI and authorship policy. Do not submit generated text as original or cite fabricated approvals or experience.

## Capstone dossier and application strategy

- Assemble the Dossier under `gsoc-discovery/`: `programme-facts.md`, `skills-inventory.md`, `readiness-matrix.csv`, `organisation-matrix.csv`, `org-notes/`, `project-idea-analysis.md`, `idea-research/`, `community-and-ai-policy.md`, `community-drafts.md`, `proposal-outline.md`, `proposal-milestones.csv`, `readiness-dossier.md`, `application-calendar.md` and `fallback-plan.md`.
- Use honest status labels: `complete`, `partial`, `unverified` or `not started`. The evidence ledger links each artefact or claim to its evidence, gaps and next action.
- The application calendar must include official milestones, UTC and converted local times, required actions and decision gates (especially refreshing the shortlist on 18 February, checking discussion feedback before 15 March, and deciding next steps on 29 April).
- Choose a primary and a realistic backup direction using evidence about fit and readiness, not prestige. Write a 30-day continuation plan for non-selection or no matching project without framing non-selection as inability.
- Never fabricate contributions, reviews, mentor interactions, eligibility results or selection odds. Label drafts, private preparation and simulations accurately.

## Assessment and supporting materials

- The 21-question quiz (`quiz-week-10.json`) preserves canonical IDs `w10-q01`–`w10-q21`, `gsoc-week-10-review`, 70% pass threshold, 1 point per question and all `single_choice` format.
- Supporting materials: `community-contact-templates.md`, `project-idea-analysis-template.md` and `organisation-matrix-template.csv`.
- Canonical `week.json` preserves global Days 64–70, seven days, 22 activity IDs, 90 minutes per day and quiz path `weeks/week-10/quiz-week-10.json`; unsupported package fields such as `prerequisites` and `teaching_policy` stay in lesson/documentation content rather than week metadata.

## Glossary

- **Mentoring organisation:** community accepted to mentor GSoC contributors for a given year.
- **Contributor:** individual who applies and, if accepted, works on a scoped project with mentor guidance.
- **Rule ledger:** source-backed table of requirements, official wording, evidence needed, status and checked date.
- **Readiness audit:** comparison of observable evidence with actual project requirements.
- **Historical lead:** organisation or idea from a previous year that is not confirmed for 2027.
- **Vertical slice:** small end-to-end implementation that proves an approach or surfaces integration risk.
- **Non-goal:** explicit exclusion that protects scope.
- **Decision gate:** scheduled point where new official information or evidence triggers a concrete choice.
- **Evidence ledger:** index of artefacts and claims with status, source, gap and next action.
