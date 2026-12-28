# Week 10, Day 3 — Organisation discovery: shortlist communities, not logos

**Global day:** 66  
**Session target:** 90 minutes  
**Goal:** Research potential mentoring organisations systematically and build a shortlist based on technical fit, community health and realistic project access.

## Learning objectives

By the end of this session, you can:

- Explain why an organisation is a working community and codebase, not a brand or popularity score.
- Use the official GSoC archive and current-year official pages without confusing historical participation with confirmed 2027 selection.
- Research an organisation across its website, code host, documentation, issues, pull requests and public communication channels.
- distinguish organisation-level fit from project-level fit and record evidence for each judgement.
- Build a discovery matrix for 5–8 candidates, score explicitly, and narrow it to a ranked shortlist of at most three communities.
- Write unanswered questions and next actions without contacting mentors prematurely or inventing evidence.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the organisation-research model, evidence standards, matrix fields and worked comparison. |
| Exercise | 45 | Research 5–8 historical or candidate communities and complete the discovery matrix. |
| Review | 15 | Rank the shortlist, check the independent challenge and complete the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Mentoring organisation:** an open-source project or community that applies to GSoC and, if accepted for that year, mentors contributors.
- **Historical lead:** an organisation that appeared in a previous GSoC year. It is useful for research practice but is not confirmation of 2027 participation.
- **Confirmed 2027 organisation:** an organisation listed on the official accepted-organisation page for 2027 after publication. Until that list is published, no organisation is confirmed.
- **Organisation-level fit:** fit between your interests, working style, communication needs and the community as a whole.
- **Project-level fit:** fit between your current evidence and the requirements of a specific project idea in the repository.
- **Community health signal:** observable evidence such as recent maintenance, issue/PR responses, release cadence, newcomer documentation, code of conduct and clear communication channels.
- **Evidence link:** a primary URL or repository path showing where a claim came from, with the date checked.
- **Discovery matrix:** a structured comparison table used to make trade-offs visible and expose disqualifying risks.

## 1. The engineering context

An organisation is not a logo or a line on a leaderboard. It is a community with a codebase, maintainers, users, communication norms, project ideas, review practices and a history of helping or failing to help new contributors. The right choice is the one whose problem space interests you and whose prerequisites, technology and expectations match your current evidence.

On 28 December 2026, the official 2027 accepted organisation list has not yet been published. The [official timeline](https://developers.google.com/open-source/gsoc/timeline) lists **18 February 2027 at 18:00 UTC** for the announcement. Until then, explore historical records such as the [GSoC archive](https://summerofcode.withgoogle.com/archive/) and the [2026 organisations](https://summerofcode.withgoogle.com/programs/2026/organizations) as research leads. The [GSoC 2027 announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html) itself suggests exploring 2026 organisations and past projects for inspiration. Historical participation does not guarantee selection in 2027, and an organisation must apply and be accepted each year.

The purpose of the longlist is not to collect as many famous names as possible. It is to learn how to inspect communities efficiently. Pick 5–8 candidates from different technical areas so you can compare trade-offs. A smaller community with clear onboarding and responsive public channels may be a better fit than a famous organisation with a huge codebase and unclear entry points. Neither fame nor obscurity is a qualification by itself.

## 2. What to inspect beyond the archive

For each candidate, leave the GSoC archive and inspect primary evidence:

- the organisation's website and mission; which users and problems does it serve?
- official source repositories and code hosts; what languages, modules and release activity are visible?
- documentation, contributor guide, code of conduct and newcomer instructions;
- issue tracker and pull requests: how are questions answered, how quickly, and in what tone?
- communication channels: forum, mailing list, chat, discussion board or issue tracker, and the contact rules;
- past GSoC project ideas and reports, if available, to understand the kind of work the community mentors;
- recent releases, commits, maintenance activity and archived/deprecated repositories;
- AI-tool policy and authorship expectations for contributions and proposals.

Check that the project is still active and that the documentation is current. A project may have several repositories; make sure you inspect the one relevant to the work you are considering. A public chat being quiet for a day does not prove hostility, and an active chat does not prove good mentorship. Look for patterns and cite concrete examples instead of making global claims from one message.

Also distinguish **organisation-level fit** from **project-level fit**. You may like an organisation's mission but find that its current project ideas require low-level systems knowledge you cannot demonstrate yet. Or you may find a project idea in a community whose communication style is less clear. Record both levels separately so a strong mission does not hide a hard prerequisite.

## 3. Build the discovery matrix

Use `gsoc-discovery/organisation-matrix.csv` or a Markdown table. The existing template `content/weeks/week-10/organisation-matrix-template.csv` includes columns for status, domain, languages, project links, fit dimensions, risks, next action and evidence links. A workable schema is:

```csv
organisation,2027_status,domain,main_languages,project_idea_links,prior_participation_years,technical_fit_1_to_5,idea_clarity_1_to_5,codebase_access_1_to_5,newcomer_docs_1_to_5,community_health_1_to_5,contact_clarity_1_to_5,ai_policy_clarity_1_to_5,personal_interest_1_to_5,major_risks,unanswered_questions,next_action,evidence_links,checked_date
Example Community,historical lead — 2027 unconfirmed,"developer tooling","Python","https://example.org/gsoc-ideas","2025; 2026",4,3,4,4,3,3,2,4,"No published AI policy; large codebase","Which subsystem is in scope? Does the project welcome early contact?","Read docs and trace one module; draft one focused question","https://example.org; https://code.example.org/community","2026-12-28"
```

Replace the example with actual researched entries; never leave the example row as a candidate in your final matrix. Scores from 1 to 5 are a comparison aid, not precision measurements. Always attach evidence and record disqualifying risks separately. A hard requirement that blocks the work should outweigh a high average score. Do not include stipend assumptions or perceived prestige as fit criteria.

Include at least one closed or older item and, where available, one discussion or documentation-adjacent item in your screening as the week's assessment expects. Mark each candidate's status clearly:

- `historical lead — 2027 unconfirmed` before the 2027 list is published;
- `confirmed 2027 organisation — verified YYYY-MM-DD` only after you inspect the official 2027 page and record the date.

After **18 February 2027 at 18:00 UTC**, refresh the matrix against the official accepted-organisation page. Remove or archive organisations that are not accepted for 2027 rather than leaving them as false candidates. Re-check current project ideas, contribution rules and AI policies because they may change with the new year.

## 4. Rank a shortlist of at most three

Narrow the matrix to at most three communities for deeper investigation. For each shortlisted community, record:

- why it fits your interests and current evidence;
- which project ideas or subsystems look realistic;
- what evidence still needs checking;
- any hard prerequisite or risk that could remove it;
- one unanswered question;
- the smallest safe next action.

Keep two or three project ideas in view rather than ten. One primary direction and one backup is often enough at this stage. Do not send messages to mentors just because you found their names. The package's contact rules and later community lessons apply: follow each organisation's published timing and channel guidance.

## 5. Common mistakes and debugging

- **Confusing historical participants with confirmed 2027 organisations.** Label every pre-announcement entry as unconfirmed and refresh after the official list appears.
- **Ranking by fame, stars or follower count.** Use evidence about fit, onboarding, communication and maintenance.
- **Inspecting only the GSoC archive.** The archive tells you who participated before; the project's own repository and docs tell you how it works now.
- **Ignoring maintenance state.** Check recent commits, releases, issue responses and whether repositories are archived or deprecated.
- **Treating a quiet channel as rejection or a friendly channel as proof of mentorship.** Look for patterns across issues, reviews and documentation.
- **Hiding disqualifying risks inside an average score.** Record blockers separately and be willing to remove a candidate.
- **Contacting mentors before checking timing.** Do not cold-message maintainers or assume every community welcomes contact in December.
- **Leaving placeholders in the matrix.** Replace example rows with real researched evidence, or mark the field as unverified rather than fabrication.

## 6. Practical task: build the discovery matrix and ranked shortlist

### Step 1 — Browse historical leads

Open the [GSoC archive](https://summerofcode.withgoogle.com/archive/) and, if useful, the [2026 organisations](https://summerofcode.withgoogle.com/programs/2026/organizations). Select 5–8 candidates from different technical areas. Record the source page and the date checked. Label all entries `historical lead — 2027 unconfirmed` unless you are working after the official 2027 list has been published and have verified it.

### Step 2 — Visit each organisation's primary sources

For each candidate, visit the organisation's official site, code host, newcomer documentation, issue tracker, pull requests and public communication channel. Capture evidence links and note recent activity, language/domain, newcomer path and contact rules. Do not rely on a search snippet when a primary page is available.

### Step 3 — Fill the matrix

Create `gsoc-discovery/organisation-matrix.csv` using the template schema or an equivalent Markdown table. For each candidate, score technical fit, idea clarity, codebase access, newcomer documentation, community health, contact clarity, AI-policy clarity and personal interest. Add major risks, unanswered questions, next action, evidence links and checked date.

### Step 4 — Rank and justify a shortlist

Select at most three communities. Write a short justification in `gsoc-discovery/org-notes/` (one file per shortlisted community) explaining the ranking, the evidence behind it, the project-level fit and what would cause you to remove the community. Include at least one unanswered question per candidate. Keep the shortlist separate from the longlist so the reasoning is visible.

### Step 5 — Complete the independent challenge

Compare two scenarios: a famous organisation with an exciting project that requires C++ systems knowledge you cannot yet demonstrate, and a smaller community with a Python project aligned with your evidence and responsive newcomer documentation. Decide using explicit criteria rather than prestige. Explain what evidence would change your decision and why a high average score cannot hide a hard blocker.

**Checkpoint:** Confirm that all 5–8 candidates have primary evidence links and checked dates, every pre-announcement entry is labelled unconfirmed, the shortlist has at most three communities, each ranking cites evidence, and no mentor has been contacted or misrepresented as confirming 2027 participation.

## Acceptance criteria

- The matrix contains 5–8 researched candidates with primary sources, checked dates and explicit 2027-status labels.
- Historical participation is clearly distinguished from confirmed 2027 participation.
- Organisation-level and project-level fit are both assessed with evidence, not just popularity.
- The ranked shortlist contains at most three communities and explains the trade-offs, risks and unanswered questions behind each ranking.
- No fabricated mentor interaction, organisation confirmation or project approval is present.

## Deliverables

- `gsoc-discovery/organisation-matrix.csv` containing 5–8 researched candidates.
- Ranked shortlist of at most three communities with justification notes under `gsoc-discovery/org-notes/`.
- A list of unanswered questions and next actions for each shortlisted community.

## Assigned lecture and learning resources

- [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) — official date for the accepted organisation announcement and contributor discussions.
- [GSoC archive](https://summerofcode.withgoogle.com/archive/) — historical organisations and projects for research practice only.
- [GSoC 2026 organisations](https://summerofcode.withgoogle.com/programs/2026/organizations) — past participant examples; not confirmed 2027 participants.
- [GSoC 2027 is here announcement](https://opensource.googleblog.com/2026/12/collaborate-code-create-gsoc-2027-is-here.html) — 2027 programme announcement and historical exploration link.
- [Finding the Right Project](https://google.github.io/gsocguides/student/finding-the-right-project) — comparing projects and communities.
- [GSoC Student Guide](https://google.github.io/gsocguides/student/) — contributor preparation guidance.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — inspecting repositories, issues and contribution paths.

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Organisation-specific guidance takes precedence for that community's project and communication expectations. Re-check time-sensitive information immediately before acting.

## Evidence to submit

- The completed `gsoc-discovery/organisation-matrix.csv` and shortlist notes.
- Source URLs and the date checked for each candidate.
- A short evidence log: observed fact, source/evidence, interpretation and unresolved question.
- One next action with a deadline.

## Reflection

1. Which candidate looked impressive at first but failed an evidence check?
2. Which organisation-level and project-level signals differed?
3. What will you re-check on or after 18 February 2027 before taking any action?
