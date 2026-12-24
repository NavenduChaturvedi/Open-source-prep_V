# Day 1 — Issue Triage: Is This a Good Task?

**Target time:** 90 minutes

## Learning goals
- Evaluate whether an issue is actionable and suitable.
- Check for duplicates, existing work and project-specific process.
- Distinguish a bug report, feature request, question and support request.
- Decide when to proceed, ask a question or walk away.

## Lecture (20 min)
### 1. Read the issue and its context
Inspect:
- title and problem statement;
- expected versus actual behaviour;
- reproduction steps and environment;
- logs/screenshots (treat unknown files cautiously);
- labels, milestones and assignee;
- linked issues and PRs;
- maintainer and contributor discussion.

An issue label such as `good first issue` is a hint, not a guarantee that it is current, unclaimed or easy.

### 2. Search before acting
Search the issue tracker for key terms, error text and affected component. Check closed issues too; the same bug may have been fixed, reopened or reported under another title. Inspect linked PRs and recent commits.

### 3. Score suitability
Ask:
- Can I explain the problem in my own words?
- Can I reproduce it or verify the requested behaviour?
- Do I understand the relevant code path from Week 8?
- Is the scope bounded?
- Is there a test strategy?
- Does the project permit me to start?
- Is the issue still relevant?

If several answers are no, do not start coding.

### 4. Respect project workflow
Some projects require an issue to be assigned, a design discussion, or explicit maintainer approval before work begins. Follow the repository's process rather than generic advice.

## Guided work (40 min)
Select up to three candidate issues in your chosen repository. For each:
1. Summarise the problem.
2. Check for duplicates and linked work.
3. Record status, labels and maintainer guidance.
4. Identify affected files/components if possible.
5. Rate scope and reproduction clarity.
6. Decide: pursue, ask a question, or reject.

## Independent exercise (20 min)
Complete `issue-assessment.md` for your strongest candidate. Include evidence links and why the task is appropriately sized.

## Exit check (10 min)
Why is a `good first issue` label insufficient? What evidence suggests work is already underway? When is it better not to take an issue?

## Evidence
Save the issue URL, assessment and decision. Do not post “I am working on this” until the project's rules allow it.

## References
- GitHub issues: https://docs.github.com/en/issues/tracking-your-work-with-issues/about-issues
- GitHub search syntax: https://docs.github.com/en/search-github/searching-on-github
