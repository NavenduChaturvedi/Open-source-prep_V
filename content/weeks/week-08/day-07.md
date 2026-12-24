# Day 7 — Investigation Dossier and Contribution Hypothesis

**Target time:** 90 minutes

## Learning goals
- Consolidate repository findings into a concise technical report.
- Separate verified facts, inferences and unknowns.
- Identify a plausible newcomer-sized area without promising a contribution.
- Explain how you would safely validate a future change.

## Build session (35 min)
Complete these files:
```text
investigation/
  report.md
  architecture-map.md
  execution-trace.md
  commands-run.md
  test-map.md
  contribution-hypothesis.md
```

Your main report should include:
1. Project purpose and users.
2. Main language, framework and supported versions.
3. Architecture summary and key entry points.
4. One verified execution trace.
5. Dependency/configuration/build overview.
6. Test architecture and exact checks run.
7. Known setup limitations and unanswered questions.
8. Links or file paths supporting each major claim.

## Contribution hypothesis (20 min)
Identify one or two possible areas to investigate further. For each:
- what behaviour or documentation area is involved;
- why it may matter;
- relevant source/test/docs paths;
- what you still need to learn;
- the smallest safe validation step.

This is a hypothesis, not an issue assignment. Week 9 will teach issue reproduction and contribution simulation.

## Quality review (20 min)
Check:
- [ ] Claims are backed by evidence.
- [ ] Assumptions are labelled.
- [ ] No secrets or tokens appear in notes.
- [ ] Commands are reproducible and include working directory.
- [ ] Test results are accurately described.
- [ ] Diagrams match actual imports/calls.
- [ ] Report is understandable to someone who has not followed your investigation.

## Weekly quiz (15 min)
Complete `quiz-week-08.json` without looking at its answer key. Review explanations afterwards.

## Evidence
Save the dossier and a short reflection: what took longest, what surprised you, and what would you inspect next?

## Next week
Week 9 moves from understanding a repository to investigating issues, reproducing behaviour, writing regression tests and preparing a contribution.
