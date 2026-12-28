# Week 10, Day 5 — Community engagement: communicate before you apply

**Global day:** 68  
**Session target:** 90 minutes  
**Goal:** Learn how to approach maintainers respectfully, ask high-signal questions and demonstrate genuine participation without spamming communities.

## Learning objectives

By the end of this session, you can:

- Choose the communication channel and timing a community actually specifies, instead of defaulting to private messages or public cold contact.
- Audit a community's contribution guide, code of conduct, newcomer documentation, discussion history and AI-tool policy using primary sources.
- Distinguish a useful technical question from a vague request, a proposal-design request or a selection-status question.
- Draft a concise community introduction, a focused question, an evidence-based progress update and a follow-up plan.
- Continue useful independent work when a maintainer does not reply immediately, without pinging, tagging or messaging them privately.
- Explain how an organisation's AI-use and authorship policy applies to contributions, communication and proposal planning.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the contact rules, channel checklist, message anatomy, follow-up expectations and AI boundaries. |
| Exercise | 45 | Audit one community, search prior discussions and draft the introduction, question, progress update and follow-up plan. |
| Review | 15 | Check the drafts against the acceptance criteria, complete the independent challenge and answer the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Community guideline:** published instructions describing how a project expects contributors to communicate, ask questions, report bugs, propose changes and behave.
- **Code of conduct:** a community's expected-behaviour policy and reporting process. Read it before participating; it is not optional etiquette.
- **Public channel:** a shared forum, mailing list, issue tracker, discussion board or chat room designated by the project for contributor questions. Public answers help future contributors and preserve context.
- **High-signal question:** a concise question that shows what you read, what you observed, what you tried and the specific point that remains unclear.
- **Minimal reproducible example:** the smallest self-contained example that demonstrates a problem or unexpected behaviour, with environment details and exact steps.
- **Progress update:** a short factual message describing completed work, evidence, the next step and any blocker or focused request.
- **Follow-up:** one polite continuation in the designated channel after a reasonable waiting period, not a repeated demand for attention.
- **Maintainer boundary:** the time, communication and scope limits of volunteers who may be busy, in another timezone or away from the project.
- **Response latency:** how long a community normally takes to respond. Check recent issues, pull requests and contribution guidance instead of assuming an instant reply.
- **AI-use disclosure:** an accurate statement of which tools were used, where they were used and what you verified, required by some organisations and disallowed by others.

## 1. The engineering context

Community engagement is not a campaign of sending identical messages to dozens of maintainers. It is a technical conversation built on prior reading, useful work and respect for the community's process. A maintainer should be able to understand why you are writing, what you already inspected and what precise help you need without opening a private message or reading a long autobiography.

The official [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) gives direct advice for applicants. Checked on 28 December 2026, its tips say to read each organisation's contributor guide before opening a pull request, check initial-contact rules, and remember that most projects require conversation before a pull request. The tips also warn that not every organisation wants people reaching out months before applications begin, that you should never contact mentors through private social media such as LinkedIn to ask project questions, and that you should start a proposal early and ask the organisation for feedback rather than waiting until the last days.

Those points matter immediately. On 28 December 2026, the official [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) lists accepted mentoring organisations for announcement on **18 February 2027 at 18:00 UTC**, with contributor discussions running **18 February–14 March 2027** and applications open **15–30 March 2027**. Before 18 February, no organisation is confirmed for 2027. You may inspect public repositories and follow normal contribution rules where a community allows it, but do not imply that an archived organisation is a 2027 mentor or ask a maintainer to predict your selection.

The purpose of this day is to build a small, auditable engagement plan: which community, which channel, what rules, what prior evidence, what question and what you will do while waiting. Drafts are a legitimate deliverable. Sending is optional and only appropriate when the community's published guidance allows it.

## 2. Choose the channel and timing from primary guidance

Before writing any message, collect the community's own instructions. Do not infer policy from a random chat message or a previous year's GSoC page.

Use this inspection checklist:

1. Locate the repository's contribution guide, community guide, support page, code of conduct and security policy.
2. Look for an explicit statement about GSoC communication, when to contact maintainers and whether an ideas page or proposal template exists.
3. Check the current GSoC organisation page after the official 2027 list is published. Before then, label the organisation `historical lead — 2027 unconfirmed` and do not describe its GSoC-specific contact preference as a confirmed 2027 rule.
4. Search issues, discussions, pull requests, mailing-list archives and chat history for an existing answer to your question.
5. Inspect recent threads to estimate normal response time and tone. Do not infer community health from one unanswered message or one enthusiastic reply.

A comparison of channels:

| Channel | Usually appropriate for | What to verify first | Avoid |
| --- | --- | --- | --- |
| Public issue tracker | Reproducible bugs, documentation errors and scoped work following the issue template | Existing issues, triage labels, template, whether the project accepts drive-by fixes | Opening duplicate issues or asking selection questions |
| Discussion board or forum | Open-ended design questions, newcomer questions and proposals the project invites there | Category, pinned posts, prior threads and whether maintainers route questions elsewhere | Posting the same question in several threads |
| Mailing list | Long-form technical discussion where the project uses it | Subscription rules, archive style and subject conventions | Sending an unrelated introduction to many lists |
| Project chat | Quick clarification on a channel the project names for newcomer or GSoC questions | Channel topic, pinned rules, whether maintainers prefer async questions | Direct messages to individuals, mass tags or repeated pings |
| Organisation's GSoC proposal channel | Application feedback only when the organisation says it accepts it and when timing is appropriate | Official GSoC page, proposal deadline, feedback format and AI policy | Asking a mentor to design or rewrite the proposal for you |

A helpful pattern is to separate **work on the open-source project** from **questions about the GSoC application**. A small documentation correction, test improvement or issue investigation can be valuable open-source work even if the project never participates in GSoC. Do not package every contribution as an audition. Do not claim a PR is "for GSoC" when the community has not framed it that way. If the project asks newcomers to discuss first, follow that route.

## 3. Anatomy of a high-signal message

A useful technical message has five parts:

1. **Context:** one sentence stating who you are and why you are writing. Keep relevant experience to one or two verifiable facts.
2. **Observation:** what you inspected and what you observed, with links, file paths, commit SHA, command output or test evidence.
3. **Attempt:** what you already checked, read or tried, including the result.
4. **Question:** one answerable question that is not already answered by the documentation.
5. **Boundary:** what you are not asking for and any constraint that affects the answer, such as environment or timing.

Compare a weak message with a stronger version:

> **Weak:** "Hi, I'm a beginner and I really want to do GSoC with your project. Please mentor me and tell me what to do. Here is my CV."

> **Stronger draft:** "Hello. I'm exploring contributor work in the project's parser. I read `CONTRIBUTING.md`, searched the issue tracker for \"empty input\" and ran the parser tests at commit `[SHA]`. Empty input currently returns `None` in `parser/core.py` and the surrounding tests expect an exception. Is the intended contract to reject empty input with `ValueError`, or is returning `None` a deliberate compatibility choice? I have not opened a PR yet and will follow the contribution guide."

The stronger draft is specific, respects prior work and asks one question. It does not request a mentor, ask for selection odds or dump private details. Adapt the structure to the community's tone; some maintainers prefer an even shorter message.

Before sending a question, test it against this checklist:

- Can someone answer it without reading your entire life story?
- Does it show the exact documentation, issue, file or command you inspected?
- Did you search for the answer first, and can you say where?
- Is it one question rather than five unrelated questions?
- Does it avoid asking "am I eligible?", "will you select me?" or "can you write my proposal?"
- Does it avoid posting identity documents, residence details, age, credentials or private correspondence?
- Is it in the channel the project specifies?

A focused technical question looks like this:

```text
Project/repository:
Commit SHA inspected:
Channel and posting rule:
What I read:
What I observed (link or command):
What I tried and result:
Question:
Why the answer matters to the next step:
Checked date:
```

When drafting an introduction, do not copy-paste the same message across communities. A short introduction is more credible when it names the specific area, a prior observation and a concrete interest in the problem. It is acceptable to say you are learning. It is not acceptable to claim a contribution, conversation, expertise or affiliation that did not happen.

## 4. Follow-up, boundaries and authorship

### Waiting and following up

Maintainers are often volunteers working across timezones and other priorities. A quiet channel for 24 hours is not a rejection. The appropriate next step is usually to continue useful independent work: read the surrounding code, run the tests, search older discussions, improve your reproduction or investigate an alternative project. If the community gives a response-time expectation, follow it. If not, wait at least several working days, then send at most one concise follow-up in the same public thread.

A follow-up adds context rather than demanding attention:

> "I have continued investigating since my question above. I confirmed that the existing test uses `[behaviour]` and added a minimal reproduction at `[local path or gist, if appropriate]`. Should I keep the current contract or propose a change through the discussion process first? No response needed immediately; I will continue with the documentation review meanwhile."

Do not send repeated "any update?" messages, tag every maintainer, open a new issue to repeat the question, or move to private social media. If someone asks you to stop or redirects the thread, follow that direction. If you receive a correction, thank the reviewer, update your notes and revise the evidence. A maintainer saying "we do not know yet" or "not now" is useful project information, not a failure of your worth.

### Progress updates

If you have an agreed piece of work or are taking part in a community task, share brief progress updates when the project expects them. Use evidence, not self-assessment:

- completed: what changed and where;
- verification: exact command, output and limitations;
- next step: the smallest useful next action;
- blocker: one focused question, if needed.

Do not post updates merely to keep a streak alive. Do not claim tests passed when they were skipped or blocked. Keep credential, personal and eligibility details out of public threads.

### AI use, authorship and safe participation

The official [GSoC 2027 AI guidance](https://developers.google.com/open-source/gsoc/resources/ai_guidance.md.txt) says each organisation has its own policy, which should be available on its GSoC page and in its documentation. Some organisations do not allow any AI use, including in writing proposals; others do not allow code generated by large language models in their codebase. The [FAQ](https://developers.google.com/open-source/gsoc/faq) states that using AI to write a GSoC proposal could result in rejection depending on the organisation's guidance, and that your proposal must be your original work. Never submit AI-generated code you do not fully understand and have not tested.

For this lesson, apply these boundaries:

- Read the organisation's current AI policy before using a tool for any community communication, code, test or proposal text.
- Do not use an AI assistant to mass-produce introductions, questions, issue comments or pull-request descriptions.
- If a tool is allowed for learning or drafting, verify every fact, command, code path and citation yourself. Follow any disclosure rule and record what you actually used.
- Do not put private eligibility evidence, credentials, unpublished correspondence or other people's personal data into a third-party tool or a public channel.
- Your final proposal must be authored in your own words and comply with the selected organisation's rules. This academy can help you study and critique, not supply a proposal to submit as yours.

## 5. Common mistakes and debugging

- **Messaging before reading the guide.** The fastest way to lose credibility is to ask a question the contributor guide already answers.
- **Assuming every community welcomes early contact.** Some ask prospective contributors to wait until organisations are announced or until their application window opens.
- **Using private social media for project questions.** The official FAQ explicitly warns against asking project questions through private social channels such as LinkedIn.
- **Sending the same introduction to dozens of maintainers.** Personal relevance and evidence cannot be mass-produced; copying also risks misstating another project's work.
- **Asking selection or eligibility questions of volunteers.** Official programme rules and your private self-check answer eligibility; maintainers cannot promise selection.
- **Writing a question without evidence.** "The parser is broken" is not actionable. A commit, input, expected result, actual result and command are.
- **Pinging after 24 hours.** A maintainer's silence usually reflects time, timezone or priorities. Continue useful work and follow the community's pace.
- **Ignoring AI policy.** A great-sounding message generated against policy can disqualify you. Read the policy, verify the facts and write in your own voice.
- **Fabricating community interaction.** Never write "the maintainer approved" or "I discussed this with a mentor" unless a real, verifiable conversation occurred and you have permission to reference it.

**Debugging challenge:** rewrite each message below so it respects the community and asks something answerable.

1. "Hi, I need a GSoC project. Please suggest an easy issue and be my mentor. I can start immediately."
2. "I ran the app and it doesn't work. Any update?" (posted in three channels with five maintainers tagged)
3. "My proposal is attached. Can you rewrite it in your style and tell me if I will be accepted?"

Record your rewrites in `gsoc-discovery/community-drafts.md` and note which rule or missing evidence each original message violated.

**Checkpoint:** Before moving on, confirm that your selected community's channel, contact timing, conduct rules and AI policy are recorded with source URLs and checked dates; that you searched existing discussions; that every draft is specific and respectful; and that no draft claims an interaction, contribution, eligibility result or selection outcome that did not happen.

## 6. Practical task: build the engagement plan and message drafts

### Step 1 — Audit one community's rules

Choose one organisation from your Day 3 shortlist, or another researched historical lead if your shortlist is not ready. Label it honestly as `historical lead — 2027 unconfirmed` unless you have verified the official 2027 list. Create `gsoc-discovery/community-and-ai-policy.md` with a table recording:

- official sources checked: contribution guide, code of conduct, support/contact page, current GSoC page or archived GSoC page if no current page exists, AI guidance and relevant discussion history;
- designated channel and whether public or private;
- contact timing rules and any GSoC-specific instructions;
- expected response style, review cadence and newcomer entry points;
- AI-use and authorship rules;
- what remains unknown and when you will re-check it;
- checked date for each source.

### Step 2 — Search for existing answers

In the designated public channel, search for at least two queries related to your intended topic or question. Record what you found, links, and whether the answer already exists. If it does, your question should change or become unnecessary. Do not create a duplicate issue or discussion to force engagement. Add the search record to `community-and-ai-policy.md`.

### Step 3 — Draft a short introduction and one focused question

Create `gsoc-discovery/community-drafts.md` as a private preparation file. Draft:

- an introduction of no more than 120 words;
- one focused technical or process question using the evidence structure from Section 3;
- the source links and checked dates that support the draft.

Check the drafts against the community's tone and rules. Do not include private eligibility evidence, age, residence proof, credentials, sensitive logs or personal contact details. Do not call the draft "sent" unless you actually send it in the proper channel and are allowed to do so.

### Step 4 — Draft a progress update and follow-up plan

In the same file, write a progress update for a realistic piece of work you are doing or could do following the community's rules. Include what changed, exact verification and limitations, the next step and one blocker if needed. Then write your waiting plan: how long you will wait, what independent work you will do meanwhile, where one follow-up may be posted, and what you will not do. Do not set a reminder to ping someone repeatedly.

### Step 5 — Complete the independent challenge and review

Rewrite the three weak messages from the debugging challenge. Then check whether your own drafts contain the same flaws: vague context, no evidence, multiple questions, selection questions, private-channel pressure, mass copy-paste or policy risk. Ask a peer to read one draft for clarity and specificity if available, and record their feedback as peer feedback, not maintainer approval.

If, and only if, the community's published guidance allows your contact at this time, you may choose to send the focused question through the designated channel and record the actual date and link. Sending is not required for this lesson; a careful private draft and rule audit are sufficient evidence of preparation.

**Checkpoint:** Confirm that `community-and-ai-policy.md` and `community-drafts.md` exist, all sources have checked dates, the introduction stays concise, the question is answerable and non-duplicative, the progress update uses evidence, the follow-up plan respects volunteer boundaries, and no fabricated interaction or policy violation appears.

## Acceptance criteria

- [ ] The channel, timing, conduct and AI policy are sourced from the community's primary documentation and include checked dates.
- [ ] Existing discussions were searched and the focused question is not an answered duplicate.
- [ ] The introduction, question, progress update and follow-up plan are specific, concise and respectful.
- [ ] The drafts avoid private social-media contact, repeated pings, mass copy-paste and selection-status questions.
- [ ] No private eligibility evidence or credentials appear in a public-facing draft.
- [ ] Any actual message is labelled as sent only with a real date and link; otherwise work is clearly labelled as a private draft.
- [ ] AI-use and authorship rules are recorded and followed, and no fabricated mentor interaction is present.

## Deliverables

- `gsoc-discovery/community-and-ai-policy.md` — audited channels, timing, contribution norms, AI policy, source links, checked dates and search record.
- `gsoc-discovery/community-drafts.md` — introduction, one focused question, progress update, follow-up plan and debugging rewrites.
- Optional actual-contact evidence if the community's guidance allowed it: channel, date and link, with no invented reply.

## Assigned lecture and learning resources

- [GSoC FAQ](https://developers.google.com/open-source/gsoc/faq) — official advice on contact timing, contribution guides, proposal feedback and AI use.
- [How GSoC Works](https://summerofcode.withgoogle.com/how-it-works) — programme expectations and community roles.
- [GSoC 2027 AI guidance](https://developers.google.com/open-source/gsoc/resources/ai_guidance.md.txt) — organisation-specific AI expectations, validation and authorship responsibilities.
- [GSoC Student Guide](https://google.github.io/gsocguides/student/) — contributor preparation, communication and proposal guidance.
- [GSoC 2027 timeline](https://developers.google.com/open-source/gsoc/timeline) — official UTC dates for organisation announcement, discussions and applications.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — contribution channels, communication norms and issue/PR etiquette.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — practical repository and community workflow.
- [GitHub Community Code of Conduct](https://docs.github.com/en/site-policy/github-terms/github-community-code-of-conduct) — respectful participation and community expectations.

**Source discipline:** official GSoC pages take precedence for programme rules and dates. Each organisation's current contribution guide and GSoC page take precedence for that community's channel, timing and AI policy. Re-check time-sensitive information immediately before acting.

## Evidence to submit

- `gsoc-discovery/community-and-ai-policy.md` with source URLs, checked dates and discussion-search record.
- `gsoc-discovery/community-drafts.md` with introduction, focused question, progress update, follow-up plan and independent-challenge rewrites.
- A short evidence log: observed fact, source/evidence, interpretation and unresolved question.
- One next action with a deadline and the condition under which you will not contact the community.

## Reflection

1. Which contact rule or channel requirement surprised you, and how would you have violated it before this lesson?
2. What evidence makes your question useful to a maintainer who has never met you?
3. What useful work can you continue while waiting for a response, and how will you know whether to follow up or move on?
