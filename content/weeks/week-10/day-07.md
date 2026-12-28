# Week 10, Day 7 — GSoC readiness dossier and personal application strategy

**Global day:** 70  
**Session target:** 90 minutes  
**Goal:** Synthesize the ten-week academy into a practical readiness dossier and a flexible strategy for the 2027 application window.

## Learning objectives

By the end of this session, you can:

- Assemble the Week 10 artefacts into one reviewable GSoC 2027 Readiness Dossier with an evidence ledger.
- Mark each artefact and claim accurately as complete, partial, unverified or not started, with next actions and deadlines.
- Build an application calendar from the official 2027 timeline, converting UTC deadlines to your local timezone and adding decision gates.
- Select a primary and backup direction using evidence about project fit, readiness and community access rather than prestige.
- Plan proposal feedback and iteration while continuing useful open-source work between milestones.
- Write a realistic contingency plan for no response, no matching project, schedule conflict or non-selection.
- Audit the dossier for fabricated interactions, unsupported eligibility claims, policy violations and misplaced private information.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the dossier architecture, status labels, decision gates, calendar discipline and contingency model. |
| Exercise | 30 | Assemble the dossier, build the verified calendar and write the primary/backup strategy and fallback plan. |
| Review | 15 | Run the integrity audit, check the checkpoint against the acceptance criteria and record residual gaps. |
| Quiz | 15 | Complete the 21-question Week 10 assessment through the academy's quiz activity. |

The four activities total 90 minutes and map to the `lesson`, `exercise`, `review` and `quiz` items in `week.json`. All three lesson activities use this file; the separate quiz activity uses `quiz-week-10.json`.

## Key terminology

- **GSoC 2027 Readiness Dossier:** the cumulative folder of source-backed preparation artefacts from Days 1–6 plus the final evidence ledger, calendar, decision memo and contingency plan.
- **Evidence ledger:** a table listing each claim or artefact, its source/location, status, what it demonstrates, remaining gap and next action.
- **Status label:** an honest state for an artefact or claim: `complete`, `partial`, `unverified` or `not started`. Completing a lesson is not itself proof of independent skill.
- **Decision gate:** a scheduled point where new official information or evidence triggers a concrete decision, such as refreshing the shortlist after the accepted organisation list is published.
- **Primary direction:** the project and community you will investigate and prepare for first because current evidence shows the strongest fit.
- **Backup direction:** a second realistic option with a different risk profile, such as a different project, codebase or community, prepared enough to switch if the primary path changes.
- **Application calendar:** a timezone-aware schedule of official milestones, organisation deadlines, preparation checkpoints, decision gates and evidence deadlines.
- **Contingency plan:** pre-agreed actions for likely setbacks such as a delayed reply, unavailable project, changed scope or non-selection.
- **Long-term contribution:** continued useful participation in open-source work beyond one application cycle, regardless of selection outcome.
- **Draft versus actual activity:** the distinction between private preparation, simulated feedback and a real message, contribution, review or mentor interaction.
- **Retrospective:** a short honest review of what you learned, what evidence is missing and what you will do next.

## 1. The engineering context

The end of this curriculum is not a promise of acceptance. It is a checkpoint: can you explain your work, navigate a community, evaluate a project, ask useful questions and plan a scoped contribution? A strong strategy includes a primary project direction, at least one realistic alternative, a schedule built on official dates, time for community participation and a fallback that still produces valuable open-source experience if GSoC does not work out.

The official [GSoC program](https://summerofcode.withgoogle.com/how-it-works) aims to bring new contributors into open-source communities and support long-term involvement. That purpose matters when planning. If your only goal is a title or a stipend, you are likely to take shortcuts, send spam or overpromise. If your goal is to become a useful contributor, then repository investigation, focused questions, small contributions, tests, documentation and honest review responses have value even if a particular application is unsuccessful.

Source-backed preparation is especially important because the 2027 process is still unfolding. On 28 December 2026, the [official 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) has published dates, but the accepted 2027 mentoring organisation list is not due until **18 February 2027 at 18:00 UTC**. Every organisation in your Day 3 matrix and every idea in your Day 4 analysis should be labelled `historical lead — 2027 unconfirmed` unless you have verified the official list after publication. The programme dates and policies can change; re-check the official pages before acting on any deadline.

Your dossier should make one thing easy for a reader: find the evidence behind every claim. If a section says "the project welcomes early contact", a source link and checked date should appear. If it says "I completed the regression test", a file, command or test result should appear. If it says "the maintainer suggested a smaller scope", a real public link or attributed, permission-appropriate note should appear. Anything else is a question or a draft, not evidence.

## 2. Assemble the readiness dossier and evidence ledger

The dossier is cumulative. Do not create a new folder for each day and abandon earlier work. Keep all artefacts under `gsoc-discovery/` and use a final index so a mentor, peer or reviewer can navigate them.

A practical directory structure is:

```text
gsoc-discovery/
  programme-facts.md              # Day 1: timeline, rules, eligibility ledger, source notes
  skills-inventory.md             # Day 2: skills evidence and limitations
  readiness-matrix.csv            # Day 2: requirements-to-evidence comparison
  organisation-matrix.csv         # Day 3: researched candidates and signals
  org-notes/                      # Day 3: shortlist justifications
  project-idea-analysis.md        # Day 4: chosen idea, repository map and questions
  idea-research/                  # Day 4: trace notes, command outputs, supporting evidence
  community-and-ai-policy.md      # Day 5: channel, timing, conduct and AI policy audit
  community-drafts.md             # Day 5: introduction, question, update and follow-up plan
  proposal-outline.md             # Day 6: proposal skeleton, risks and policy notes
  proposal-milestones.csv         # Day 6: milestone plan and fallbacks
  application-calendar.md         # Day 7: official dates, local times and decision gates
  fallback-plan.md                # Day 7: contingency and continuation plan
  readiness-dossier.md            # Day 7: index, evidence ledger, decision memo and audit
```

The exact file names can differ if they remain clear and consistent, but every artefact should be linked from `readiness-dossier.md`. Record each artefact's status using one of four labels:

| Status | Meaning | What to write next |
| --- | --- | --- |
| `complete` | Required section exists, has primary evidence or a verifiable output, and passes its acceptance criteria | Record evidence location and checked date; keep current if rules change |
| `partial` | Some required work exists, but a material gap or unverified claim remains | Name the gap, next action, proof standard and deadline |
| `unverified` | A claim, assumption or external dependency has not been checked | State the source needed, how it will be checked and what changes if false |
| `not started` | The artefact or check has not been produced | Decide whether it is necessary before the next decision gate or deliberately defer it |

Do not use "done" for a file that merely contains copied text or an unlabelled simulation. A Week 9 contribution dossier that clearly labels a local simulation as simulation is strong evidence of workflow discipline; a fictional claim of an upstream merged PR is disqualifying evidence.

A useful evidence ledger has one row per artefact or major claim:

| Artefact or claim | Source / evidence location | Status | What it demonstrates | Gap or limitation | Next action and due date |
| --- | --- | --- | --- | --- | --- |
| 2027 contributor deadline and local time | `programme-facts.md`; official timeline; checked 2026-12-28 | complete | Can extract and convert official deadlines | Dates may change | Re-check 2027-02-18 and 2027-03-15 |
| Eligibility requirements | `programme-facts.md`; FAQ and rules checked 2026-12-28 | partial | Knows where official rules live | One personal item still needs private verification | Review privately by 2027-01-15; do not publish evidence |
| Skills for target project | `skills-inventory.md`; Weeks 1–9 artefacts | partial | Can demonstrate tests and API work | Async subsystem gap remains | Complete trace and two edge-case tests by 2027-01-20 |
| Target organisation status | `organisation-matrix.csv` | unverified | Historical lead only | 2027 list not published | Refresh after 2027-02-18 18:00 UTC announcement |
| Proposal outline and milestones | `proposal-outline.md`, `proposal-milestones.csv` | partial | Scoped plan exists with risks and buffer | Needs repository feedback and mentor discussion | Ask one focused question when community timing permits |

Use relative links when files are local, and full URLs with checked dates for external sources. Never place identity documents, residence proof, age records, medical details, credentials or private correspondence in the dossier or a public repository. Mark private eligibility checks as `needs private verification` and keep the underlying evidence separate and secure.

## 3. Build a timezone-aware calendar and decision gates

The calendar is not a copy of the timeline page. It translates official milestones into actions you can actually take, local times you can verify and decision gates that update your plan.

Re-check the [official GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) and record the checked date. As of 28 December 2026, the key 2027 milestones are:

| Official milestone | UTC date/time or window | Your action | Decision gate |
| --- | --- | --- | --- |
| Organisation applications open | 18 January 2027, 18:00 UTC | No applicant action required; optionally monitor announcements | Confirm preparation plan remains aligned with official sources |
| Organisation application deadline | 2 February 2027, 18:00 UTC | Continue skill and project preparation; do not treat any organisation as confirmed | Check whether any official updates changed your assumptions |
| Accepted mentoring organisations published | 18 February 2027, 18:00 UTC | Open official list; refresh organisation matrix; verify current ideas, contribution rules and AI policies | Remove unaccepted organisations; choose communities to investigate further |
| Contributor discussions | 18 February–14 March 2027 | Ask focused questions through published channels; draft and revise proposal outline with real project context | Record actual feedback; if no response or no fit, activate backup plan |
| Contributor application period opens | 15 March 2027, 18:00 UTC | Complete final checks and submit early if you are applying; respect earlier organisation deadlines | Only submit verified, learner-authored proposal in required format |
| Contributor application deadline | 30 March 2027, 18:00 UTC | Submit before the deadline; retain confirmation and final version | No new applications after deadline; preserve evidence for review |
| Organisation administrator rankings due | 20 April 2027, 18:00 UTC | No applicant action; continue open-source work | Avoid pestering mentors for ranking predictions |
| Accepted contributor projects announced | 29 April 2027, 18:00 UTC | Check official outcome via programme communication | If accepted, enter bonding plan; if not, start 30-day fallback plan |
| Community bonding | 29 April–23 May 2027 | For accepted contributors: setup, documentation, mentor communication and milestone agreement | Agree check-ins and confirm project scope before coding |
| Coding begins | 24 May 2027 | Follow agreed plan and communication rhythm | Track first vertical slice and risk triggers |
| Midterm evaluation window | 5–9 July 2027, 18:00 UTC deadlines for standard 12-week projects | For accepted contributors: submit required evaluation/work update per instructions | Review progress and adjust scope with mentor |
| Final work and evaluation window | 16–23 August 2027 (standard 12-week projects); mentor evaluations follow 23–30 August | For accepted contributors: finalise work product, tests/docs and evaluation | Submit final deliverables according to official instructions |
| Extended timelines | Coding continues through 1 November 2027; final extended deadline 1 November 2027 at 18:00 UTC, mentor evaluations 8 November 2027 | Only if your accepted project has an agreed extended timeline | Confirm actual schedule with mentor and official instructions |

Convert every deadline you rely on into your own timezone and show the calculation. For example:

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

deadline_utc = datetime(2027, 3, 30, 18, 0, tzinfo=timezone.utc)
local_deadline = deadline_utc.astimezone(ZoneInfo("Asia/Kolkata"))
print("UTC:", deadline_utc.isoformat())
print("Local:", local_deadline.isoformat())
```

Replace `Asia/Kolkata` with your own zone and verify the result with a second method such as a calendar application. Record both the official UTC value and your converted local value. A reminder is helpful, but it is not proof that a date will not move; re-check the official timeline before relying on it.

Plan proposal work early. The [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) advises starting early and asking the organisation for feedback rather than waiting until the final days. During the discussion window, use the organisation's published channel, ask specific questions and keep your own revision notes. A mentor reply is not a promise of selection or approval; it is input that you should verify and incorporate where appropriate.

## 4. Choose primary and backup directions and plan for setbacks

### Choosing directions

Use explicit criteria rather than prestige. Compare at least one primary and one backup option, ideally with different risks so that one setback does not wipe out all preparation:

| Criterion | Evidence to compare | Primary | Backup |
| --- | --- | --- | --- |
| Problem interest | Actual project idea and user problem; can you explain why it matters? | Describe | Describe |
| Technical fit | Repository requirements compared with `skills-inventory.md` and evidence links | Strong / partial / gap | Strong / partial / gap |
| Realistic access | Contribution guide, codebase setup, newcomer docs, response norms and contact policy | Cite | Cite |
| Scope and schedule | Project size, likely duration, dependencies and your available weekly hours | Estimate | Estimate |
| Community and AI policy | Code of conduct, communication channel and allowed AI use | Cite or mark unknown | Cite or mark unknown |
| Learning value if not selected | Skills, artefacts and relationships you can still gain | Describe | Describe |

Your primary direction should have enough evidence to justify time investment, not just excitement. Your backup should be a real alternative, not a vague last resort. Label any 2027 organisation as unconfirmed until the official list is published, and re-check the backup after 18 February as well.

Do not apply just because an organisation is famous or because its project uses a fashionable technology. A smaller community with clear newcomer documentation, an accessible codebase, responsive public review and a project you can explain in detail may be stronger than a prestigious name with a hard prerequisite gap. At the same time, do not underestimate yourself or hide a gap; show the next action that closes it.

### Contingency planning

A contingency plan protects your learning and the community's time. Write concrete triggers and responses:

- **No reply from a community contact:** wait per community norms, continue independent investigation, make at most one polite follow-up in the public channel, then proceed with the backup or a different project. Never move to private social media or ping multiple maintainers.
- **No matching project after 18 February:** revisit the organisation matrix, check other accepted communities whose work matches your evidence, or continue contributing to a project without tying it to GSoC. Update the calendar and proposal outline rather than forcing a poor fit.
- **Project scope changes or project removed:** ask a focused clarification question when appropriate, verify from the current page and be ready to switch ideas. Do not rely on an unconfirmed historical idea as a guaranteed 2027 placement.
- **Schedule conflict or reduced availability:** reassess honestly. Choose a smaller project size or another cycle if necessary, or protect essential scope with mentor agreement. Do not promise hours you cannot sustain.
- **Not selected:** do not frame non-selection as proof of inability. Use the 30-day continuation plan: preserve relationships, address review feedback, finish a small useful contribution if appropriate, improve one skill gap and prepare for future opportunities. Keep all interactions professional.
- **Accepted:** confirm official instructions, enter community bonding seriously, agree communication and milestones and protect your schedule. Remember that acceptance does not remove the need to author work responsibly and follow AI policy.

### Skills and strategy beyond this programme

The strongest fallback is not a consolation prize. If you maintain one project relationship, make a defensible small contribution, learn to respond to review and improve your engineering evidence, you have gained skills that matter beyond GSoC. Do not stalk maintainers, demand feedback or make your self-worth contingent on selection. Contribute at a pace that respects both the community's time and your studies or work.

## 5. Common mistakes and debugging

- **Putting trust in an unsupported claim.** Add a source, checked date or label it as an assumption or question.
- **Treating lesson completion as readiness.** The dossier must show evidence and limitations, not just ticked boxes.
- **Leaving eligibility items public.** Keep identity, age, residence and private evidence out of the dossier and public channels.
- **Writing a calendar in one abstract timezone.** Convert deadlines to your timezone and show the calculation.
- **Putting all preparation into one unconfirmed organisation.** Keep a backup and refresh after the official 2027 list is published.
- **Fabricating interactions or contributions.** Never invent a mentor reply, review, issue, PR, merge or eligibility status. Label drafts and simulations honestly.
- **Asking for selection predictions.** Mentors do not guarantee outcomes; ask technical or process questions instead.
- **Using prohibited AI for proposal text.** Follow the organisation's policy; write your final proposal yourself and record only actual permitted use.
- **Letting the dossier go stale.** Update statuses, dates and links after new announcements; mark old evidence as historical where needed.

**Debugging challenge:** A learner submits a dossier containing a broken link, a screenshot without a commit SHA, an eligibility table marked "verified" without private checks, a claim of "maintainer said I will be selected" with no record, and a calendar that only says "March deadline". Identify each integrity problem and rewrite the entries as they should appear in an honest dossier. Explain what evidence would be needed before each claim can become `complete`.

**Checkpoint:** Before moving to the quiz, confirm that the dossier index links every artefact, every evidence-ledger row has a status, source and next action where needed, the calendar has local timezone verification and decision gates, the primary and backup directions are justified, and the fallback plan is realistic. Confirm that no private eligibility evidence or fabricated activity appears.

## 6. Practical task: assemble the capstone dossier and execution plan

### Step 1 — Inventory and link the artefacts

Create `gsoc-discovery/readiness-dossier.md`. List every artefact from Days 1–6 under `gsoc-discovery/`, with a relative link, last-updated date and one-line purpose. If an artefact is missing or incomplete, say so; do not replace it with a fictional summary. Verify that each file exists and that links are readable.

### Step 2 — Build the evidence ledger

In `readiness-dossier.md`, add an evidence ledger with one row per artefact and major claim. Use the columns shown in Section 2: artefact or claim, source/evidence location, status, what it demonstrates, gap or limitation, next action and due date. Mark every claimed skill or preparation strength with a concrete evidence link or `unverified`. Include at least one limitation and at least one open question. Keep private eligibility details out of this file.

### Step 3 — Build the verified application calendar

Create `gsoc-discovery/application-calendar.md`. Record the checked date for the official timeline and include all 2027 milestones relevant to a contributor, from organisation announcement through final evaluations. For each entry, show UTC date/time, converted local date/time and timezone name, action required, evidence or reminder location, and the decision gate. Convert at least the accepted-organisation announcement, discussion window, contributor application window, accepted-projects announcement and final deadline correctly. State that dates are time-sensitive and must be re-checked.

### Step 4 — Write the decision memo and 30-day fallback plan

Add a decision memo to `readiness-dossier.md` naming your primary direction, backup direction, evidence for each, current gaps and what would cause you to switch. Then create `gsoc-discovery/fallback-plan.md` containing:

- a 30-day continuation plan if not selected, including one project relationship to maintain, one review or feedback item to address, one skill gap to close and one useful contribution to attempt only if project policy allows;
- a plan for no reply or no matching project during the discussion/application window;
- a plan for schedule conflict or reduced availability;
- a short note on how you will behave professionally if accepted or not accepted.

Do not promise a contribution outcome in advance; define observable actions and evidence.

### Step 5 — Run the integrity audit and complete the quiz

Audit the dossier against this checklist:

- every external claim has a primary source, URL and checked date where appropriate;
- every local artefact link resolves;
- pre-announcement organisations are labelled `historical lead — 2027 unconfirmed`;
- no eligibility, selection, mentor contact or project approval is invented;
- all AI use follows the relevant policy and any disclosure is accurate;
- no private sensitive information is in shared files;
- the calendar shows timezone conversion and decision gates;
- the fallback plan is realistic and respects community boundaries.

Record the audit and remaining gaps in `readiness-dossier.md`. Then complete the Week 10 quiz through the separate quiz activity. The quiz checks your understanding of the week; it does not make you eligible or guarantee selection.

**Checkpoint:** Confirm that `readiness-dossier.md`, `application-calendar.md` and `fallback-plan.md` exist, the evidence ledger has honest statuses and next actions, the calendar is timezone-aware, the decision memo names primary and backup directions, and the integrity audit finds no fabricated activity or private-data leak.

## Acceptance criteria

- [ ] The dossier links all Week 10 artefacts, states their status honestly and records concrete gaps or limitations.
- [ ] The evidence ledger traces each major claim to a real source, artefact or explicit `unverified` status.
- [ ] The calendar includes official 2027 milestones, verified UTC-to-local conversions, actions and decision gates.
- [ ] Primary and backup directions are justified by evidence about fit, readiness and community access.
- [ ] The fallback plan covers no reply, no matching project, schedule conflict and non-selection without framing non-selection as personal failure.
- [ ] No fabricated mentor interaction, contribution, approval, eligibility result or selection claim appears.
- [ ] Private eligibility evidence is kept out of public/shared files, and AI/authorship policy is respected.
- [ ] The Week 10 quiz is completed through the quiz activity and the dossier audit is recorded.

## Deliverables

- `gsoc-discovery/readiness-dossier.md` — indexed dossier, evidence ledger, decision memo, audit and open questions.
- `gsoc-discovery/application-calendar.md` — 2027 calendar with UTC and local times, actions and decision gates.
- `gsoc-discovery/fallback-plan.md` — 30-day continuation plan and contingency responses.
- Completed Week 10 quiz attempt through the academy quiz activity (the attempt records your score; it does not guarantee eligibility or selection).

## Assigned lecture and learning resources

- [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) — official 2027 milestones, evaluation windows and UTC deadlines.
- [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) — eligibility, beginner definition, project sizes, proposal feedback and AI guidance.
- [GSoC Programme Rules](https://summerofcode.withgoogle.com/rules/) — binding programme rules.
- [How GSoC Works](https://summerofcode.withgoogle.com/how-it-works) — programme roles, community bonding and long-term open-source purpose.
- [GSoC 2027 AI guidance](https://developers.google.com/open-source/gsoc/resources/ai_guidance.md.txt) — organisation-specific AI policies, validation and authorship responsibilities.
- [GSoC Student Guide](https://google.github.io/gsocguides/student/) — contributor preparation, proposal and timeline guidance.
- [Finding the Right Project](https://google.github.io/gsocguides/student/finding-the-right-project) — comparing project ideas and planning fit.
- [GSoC archive](https://summerofcode.withgoogle.com/archive/) — historical organisations and projects for research practice only; not confirmation of 2027 participation.
- [GSoC 2027 announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html) — programme context and preparation links.
- [Python `zoneinfo` documentation](https://docs.python.org/3/library/zoneinfo.html) — timezone conversion reference for calendar planning.

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Each organisation's current pages take precedence for its own project and communication expectations. Re-check time-sensitive information immediately before acting and label all drafts and historical material honestly.

## Evidence to submit

- `gsoc-discovery/readiness-dossier.md`, `gsoc-discovery/application-calendar.md` and `gsoc-discovery/fallback-plan.md`.
- The evidence ledger with artifact links, statuses, limitations and next actions.
- Calendar conversion evidence and checked dates for official sources.
- Integrity-audit notes and the completed Week 10 quiz attempt record.

## Reflection

1. Which dossier claim was weakest when you tried to attach evidence, and what will you do about it before the discussion window?
2. Which decision gate could most change your strategy, and is your backup genuinely viable rather than an afterthought?
3. What will you continue contributing or learning even if GSoC 2027 does not select you, and how will you keep that work sustainable?
4. How did you keep your own authorship, community trust and honesty intact throughout the preparation?
