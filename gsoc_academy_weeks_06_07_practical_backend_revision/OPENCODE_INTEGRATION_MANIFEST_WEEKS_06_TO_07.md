# OpenCode integration manifest — Weeks 6–7 (practical backend revision)

## Intent
Import these revised Week 6 and Week 7 packs as the practical backend engineering continuation of the learner's existing DBMS knowledge. The learner has already completed DBMS. Do not present these weeks as a second introductory DBMS course.

## Important teaching-level change
- Treat SQL syntax, relational modelling, keys, joins, indexes, ACID vocabulary and SQL/NoSQL categories as prerequisites.
- Keep any recap to a short paragraph only when it is necessary to understand a coding decision.
- Preserve the added `Practical build` / `Practical lab` sections in every daily lesson. These are core curriculum, not optional appendices.
- Emphasise implementation, debugging, automated tests, profiling, query plans, evidence and engineering decisions.
- Do not replace hands-on tasks with long theoretical explanations or generic summaries.

## Package contents
- Week 6 and Week 7 folders, each with seven daily Markdown lessons, week metadata and resource map.
- `REVISION_NOTES_WEEKS_06_TO_07.md`.

## Integration requirements
1. Read this manifest and all 14 daily lessons before integrating.
2. Replace the earlier Week 6–7 package with this revised version; do not append duplicate days.
3. Preserve global day numbers 36–49, activity IDs, filenames, ordering and 90-minute sessions.
4. Do not modify Weeks 1–5, programme metadata, learner progress or quiz data.
5. Preserve all code blocks, tables, practical tasks and clickable resource links.
6. Use SQLAlchemy 2.x conventions. Older Corey Schafer videos are conceptual references only where their syntax differs.
7. RepoExplorer remains the shared engineering thread across both weeks: Week 6 builds the service; Week 7 measures, hardens and improves it.
8. Preserve explicit test requirements, offline mocking, query-plan evidence and benchmark deliverables.
9. Run the repository's actual content validator and automated tests. Report exact results and any schema adaptation.

## Acceptance checks
- Exactly seven days per week, fourteen lessons total.
- Global days 36–49 and unique existing activity IDs.
- 90 minutes per day.
- Every day contains a practical build/lab with a concrete deliverable.
- Week 6 culminates in a tested GitHub-backed Flask API with persistence.
- Week 7 culminates in a measured, indexed, tested and security-reviewed RepoExplorer backend.
- No duplicate introductory DBMS chapter is added.
