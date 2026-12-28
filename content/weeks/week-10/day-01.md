# Week 10, Day 1 — GSoC 2027: programme model, rules and the real timeline

**Global day:** 64  
**Session target:** 90 minutes  
**Goal:** Understand what GSoC is, what it is not, the official 2027 dates, and how to verify eligibility without relying on hearsay.

## Learning objectives

By the end of this session, you can:

- Explain the purpose and structure of Google Summer of Code using official sources rather than folklore.
- Distinguish organisation selection from contributor selection and describe the roles of contributor, mentor, organisation administrator and Google programme administrator.
- Record the published 2027 milestones in UTC and convert a deadline to a local timezone without guessing.
- Separate official eligibility rules from advice, technical prerequisites and assumptions.
- Build a source-backed rule and eligibility ledger that marks what is verified, what still needs private checking and what is not applicable.
- Refuse to treat this curriculum as an eligibility decision, a selection guarantee or an official GSoC communication.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the programme model, official 2027 timeline, eligibility rules and source-discipline guidance. |
| Exercise | 45 | Build the GSoC 2027 rule and eligibility ledger from the timeline, FAQ, rules and 2027 announcement. |
| Review | 15 | Check the independent challenge, compare notes with the acceptance criteria and record open questions. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **GSoC:** Google Summer of Code, a mentored open-source contribution programme run by Google in which contributors work with accepted mentoring organisations. It is not an internship, employment or a recruitment programme.
- **Mentoring organisation:** an open-source project or community accepted by Google to mentor contributors for that year.
- **Contributor:** an individual applicant who applies through the GSoC site and, if accepted, works on a scoped project with mentor guidance.
- **Mentor:** a community member who guides a contributor. Mentors do not guarantee selection, employment or a particular outcome.
- **Organisation administrator:** a community representative responsible for an organisation's GSoC application, project ideas, mentoring coordination and evaluations.
- **UTC:** Coordinated Universal Time, the timezone used by the official GSoC timeline. Convert deadlines to your own timezone and verify them before relying on them.
- **Rule ledger:** a source-backed table recording a requirement, the official wording or a careful paraphrase, the primary source URL, the evidence needed, status and last-checked date.
- **Open-source beginner:** the FAQ's defined category for someone with minimal open-source experience; check the current FAQ wording rather than assuming a label.
- **Community bonding:** the required period after contributor selection and before coding begins, used to meet mentors, read documentation and agree on milestones.

## 1. The engineering context

GSoC is a mentored open-source contribution programme, not a conventional internship, a guaranteed job, a prize for writing the longest proposal, or a recruitment pipeline for Google. The official FAQ says the goal is to bring new contributors into open-source communities and that participants are independent developers receiving a stipend, not Google employees or interns. The 2027 announcement describes the programme as the 23rd edition and points contributors to past projects, the Contributor Guide, the Programme Rules and the FAQ for preparation.

That distinction changes how you prepare. You are not trying to game a hiring process. You are trying to understand a real problem in a community, make a small contribution responsibly, communicate clearly and present a credible plan. Selection is competitive and depends on many factors outside this academy's control. Completing this curriculum proves only that you practised specific engineering skills; it does not prove eligibility, guarantee a mentor response or guarantee selection.

For this week, keep one cumulative **GSoC 2027 Readiness Dossier** under `gsoc-discovery/`. Day 1 starts it with a programme and eligibility checklist. Later days add a readiness matrix, organisation research, project analysis, community notes, a proposal outline and an engagement plan. Every important claim in the dossier should point to a primary source and the date you checked it.

## 2. Programme roles and the two selection stages

GSoC has two distinct selection stages that beginners often blur together:

1. **Organisation selection.** Open-source projects apply to become mentoring organisations. Google programme administrators review the applications and publish the accepted organisation list. An organisation accepted for one year must apply again in a later year; historical participation is not confirmation of 2027 participation.
2. **Contributor selection.** After accepted organisations are published, potential contributors research those organisations, discuss project ideas through the channels each organisation specifies, prepare proposals and submit them through the official GSoC site. Mentors and organisation administrators review and rank proposals, and Google announces accepted contributor projects.

The 2027 official timeline lists organisation applications from **18 January to 2 February 2027**, with the organisation deadline at **18:00 UTC** on 2 February. Google reviews the applications between 2 and 17 February. The list of accepted mentoring organisations is scheduled for **18 February 2027 at 18:00 UTC**.

Contributor discussions run **18 February–14 March 2027**. The contributor application period begins **15 March 2027 at 18:00 UTC** and the deadline is **30 March 2027 at 18:00 UTC**. Proposal rankings from organisation administrators are due **20 April 2027 at 18:00 UTC**, and accepted contributor projects are announced **29 April 2027 at 18:00 UTC**. Community bonding runs **29 April–23 May 2027**. Coding officially begins **24 May 2027**. For a standard 12-week coding project, the timeline lists midterm evaluations around **5–9 July 2027** and final work products around **16–23 August 2027**; extended timelines continue to **1 November 2027**.

The general timing page and the official timeline can change. Always open [the official GSoC timeline](https://developers.google.com/open-source/gsoc/timeline) immediately before planning a deadline and record the date and timezone you checked. The [GSoC 2027 announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html) currently gives the March 15–30, 2027 contributor application period at 18:00 UTC, consistent with the timeline. A blog post is useful context; the official timeline is the primary scheduling source.

## 3. Eligibility and programme constraints

Eligibility is a gate, not a guess. The official FAQ currently lists requirements including:

- being at least 18 years old at registration;
- being eligible to work in your country of residence;
- being a student or a beginner to open-source development;
- having been accepted into GSoC no more than once previously;
- not residing in a U.S. embargoed country, with additional current FAQ restrictions that you must read directly.

The FAQ also defines "beginner" with examples and states that regular contributors to an open-source project are not beginners. It describes proposals as individual submissions and states that applicants may submit up to two proposals, but only one can be accepted. Some rules and country restrictions are sensitive and time-sensitive. Do not copy old forum answers. Read the current [Programme Rules](https://summerofcode.withgoogle.com/rules/), [FAQ](https://developers.google.com/open-source/gsoc/faq) and [How GSoC Works](https://summerofcode.withgoogle.com/how-it-works) yourself.

Project sizes are described in the FAQ as approximately **90 hours (Small)**, **175 hours (Medium)** or **350 hours (Large)**. The general timing says about 75% of projects are 12 weeks, while project length can range from 8 to 22 weeks. Start dates are fixed, and end dates can be extended up to 22 weeks if the mentor and contributor agree. Do not promise a fixed schedule or assume every idea is a standard 12-week project without reading the current project description and asking the organisation.

Eligibility details are private. Keep personal evidence in a private checklist and never post identity documents, residence proof, age information, credentials or personal contact details in a public issue, chat or shared repository. If a requirement is uncertain, mark it `needs private verification` and check the official rules rather than asking strangers to decide.

## 4. A source-backed rule ledger

A rule ledger forces you to separate facts from assumptions. Use a Markdown table or CSV file such as `gsoc-discovery/programme-facts.md`:

| Requirement or milestone | What the primary source says | Source URL | Evidence needed | Status | Checked |
| --- | --- | --- | --- | --- | --- |
| Contributor application deadline | Official timeline lists 30 March 2027, 18:00 UTC | Timeline link | Local timezone conversion and calendar reminder | verified on 2026-12-28 | 2026-12-28 |
| Age at registration | FAQ states 18+ at registration | FAQ link | Private self-check against current rules | needs private verification | 2026-12-28 |
| Student or open-source beginner | FAQ defines beginner with examples | FAQ link | Private evidence and honest self-assessment | not yet verified | 2026-12-28 |
| Organisation accepted for 2027 | Accepted list due 18 February 2027, 18:00 UTC | Timeline link | Check official 2027 organisation page after announcement | pending official list | 2026-12-28 |

A small script can convert a UTC deadline while you are planning, but it must not replace reading the official page:

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

deadline_utc = datetime(2027, 3, 30, 18, 0, tzinfo=timezone.utc)
local_deadline = deadline_utc.astimezone(ZoneInfo("Asia/Kolkata"))
print("UTC:", deadline_utc.isoformat())
print("Local:", local_deadline.isoformat())
```

If your operating system lacks timezone data, install the `tzdata` package for Python rather than guessing an offset by hand. Record both the UTC value from the official source and the local value you calculated. A calendar reminder is a convenience, not proof that the date will not change.

## 5. Common mistakes and debugging

- **Treating a blog or social post as rules.** Use the official timeline, rules, FAQ and organisation guidance; blogs and videos are secondary context.
- **Confusing organisation acceptance with contributor acceptance.** An organisation being listed for 2027 does not mean your idea, application or project will be accepted.
- **Assuming past organisations are confirmed for 2027.** Before the official list is published, label every candidate `historical lead — 2027 unconfirmed`.
- **Assuming the academy guarantees eligibility or selection.** Completing lessons, passing quizzes or earning badges does not make you eligible or selected.
- **Ignoring timezones.** A deadline at 18:00 UTC may fall on a different local date; calculate and double-check it.
- **Sharing sensitive eligibility evidence publicly.** Keep age, residence and identity evidence private and share only what a trusted official process requests.
- **Using AI to write application prose as your own.** Check the official FAQ and organisation-specific AI policy; authorship and honest tool use matter. This lesson helps you learn and plan, not outsource an application.
- **Debugging a disagreement by argument.** When sources conflict, cite the exact page and date, prefer the official programme rules for programme questions and the organisation's published guidance for its own process, then ask a focused clarification question through its approved channel.

## 6. Practical task: build the 2027 programme and eligibility ledger

### Step 1 — Collect primary sources

Open the [official GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline), [FAQ](https://developers.google.com/open-source/gsoc/faq), [Programme Rules](https://summerofcode.withgoogle.com/rules/), [How GSoC Works](https://summerofcode.withgoogle.com/how-it-works) and [2027 announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html). Record the date you checked each page.

### Step 2 — Extract milestones into UTC

Create `gsoc-discovery/programme-facts.md` with a section for the 2027 timeline. List organisation applications, accepted organisations, discussion window, contributor application window and exact UTC deadline, accepted projects, community bonding and coding start. Mark any date that changes later as time-sensitive.

### Step 3 — Convert one critical deadline

Use the Python `zoneinfo` snippet or your calendar tool to convert the 30 March 2027 18:00 UTC deadline to your local timezone. Show the calculation, the local date and time and the timezone name. Do not rely on a remembered offset.

### Step 4 — Screen eligibility privately

Add an eligibility table with every current FAQ requirement, the exact source, the private evidence you need, your status and a last-checked date. Use statuses such as `verified`, `needs private verification`, `not eligible` or `not applicable`. Do not paste private documents into the file.

### Step 5 — Write the independent challenge correction

In your own words, correct this statement: "GSoC is only for university students and you need a 10+ merged PR history to be eligible." Explain which parts are inaccurate or incomplete, cite the FAQ and rules, and distinguish eligibility requirements from an organisation's technical expectations. Add one open question you will verify before applying.

**Checkpoint:** Before moving on, confirm that every milestone in `programme-facts.md` has a primary source and checked date, that at least one deadline has been converted to local time, that every eligibility item has a status, and that your private evidence has not been placed in a public file. Do not invent an organisation list or a mentor conversation.

## Acceptance criteria

- You explain GSoC as a mentored open-source programme and correctly reject the claim that it is an internship, job guarantee or recruitment programme.
- Your timeline matches the official 2027 timeline, includes UTC deadlines and identifies at least one local-time conversion.
- Your eligibility ledger cites the current official rules and FAQ, separates official rules from advice and marks unresolved personal items for private verification.
- You distinguish historical organisation participation from confirmed 2027 participation.
- You do not claim eligibility, selection, mentor contact or proposal approval without evidence.

## Deliverables

- `gsoc-discovery/programme-facts.md` containing the 2027 timeline, timezone conversion, rule ledger, eligibility checklist and independent-challenge correction.
- A short list of unresolved questions and one next action with a deadline.
- Evidence of the source URLs and checked dates.

## Assigned lecture and learning resources

- [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) — official dates, UTC deadlines and programme stages; primary scheduling source.
- [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) — eligibility, beginner definition, project sizes, proposal rules and AI guidance.
- [GSoC Programme Rules](https://summerofcode.withgoogle.com/rules/) — binding programme rules.
- [How GSoC Works](https://summerofcode.withgoogle.com/how-it-works) — programme model, roles and expectations.
- [Get Started](https://summerofcode.withgoogle.com/get-started) — official contributor and organisation entry points.
- [GSoC 2027 is here announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html) — 2027 announcement and preparation links.
- [GSoC Contributor Guide](https://google.github.io/gsocguides/student/) — official contributor preparation guidance.
- [Python `zoneinfo` documentation](https://docs.python.org/3/library/zoneinfo.html) — timezone conversion reference.

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Organisation-specific guidance takes precedence for that community's project and communication expectations. Re-check time-sensitive information immediately before acting.

## Evidence to submit

- The completed `gsoc-discovery/programme-facts.md` deliverable.
- Source URLs and the date checked.
- A short evidence log: observed fact, source/evidence, interpretation and unresolved question.
- One next action with a deadline.

## Reflection

1. What did you verify rather than assume?
2. Which eligibility item or date is still uncertain, and how will you check it privately?
3. What is the smallest useful next action you can take even if GSoC selection never happens?
