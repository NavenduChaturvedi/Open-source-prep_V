# OpenCode integration manifest — Weeks 8–9

## Package contents
- `gsoc_academy_week_08/week-08/`: 7 daily lessons, `week.json`, `overview.md`, `README.md`, `revision.md`, `resources.md`, `quiz-week-08.json`.
- `gsoc_academy_week_09/week-09/`: same structure for Week 9.

## Required integration behaviour
1. Inspect the live repository's Week 8 and Week 9 content, metadata, quizzes, activity IDs and progress records before editing.
2. Use the package as proposed content, but adapt paths and metadata to the canonical application schema.
3. Preserve existing week IDs, activity IDs, quiz IDs, question IDs, scoring rules and learner progress wherever canonical records already exist. Do not blindly overwrite IDs from this package.
4. Map global Days 50–56 to Week 8 and Days 57–63 to Week 9 only after confirming the current programme numbering. Preserve seven days per week and 90 minutes/day.
5. Replace content in place; do not create duplicate weeks, activities, quizzes or question banks.
6. Keep Weeks 1–7 and Week 10 untouched. Do not perform full-platform testing or a production import unless explicitly requested.
7. Inspect the current Supabase-backed content loading/import path. Do not invent columns or bypass the canonical import mechanism.
8. Validate all resource links. HTTPX source paths and issues can change; capture the commit SHA used for study and do not claim a live issue is available without checking.
9. Do not claim a PR was submitted, approved or merged unless it actually happened.

## Suggested content destinations
- Week 8: `content/weeks/week-08/`
- Week 9: `content/weeks/week-09/`

Adapt to the actual repository conventions. The canonical `week.json` activity shape in this package uses one 90-minute lesson activity per day; if the application currently uses multiple activity types, preserve the established live schema and IDs rather than forcing this representation.

## Acceptance checks
- Exactly 14 daily lesson files integrated.
- Seven days/week, 90 minutes/day, correct global day numbering.
- Quiz content matches lessons; preserve canonical quiz/question IDs and pass threshold.
- No modifications to Weeks 1–7, Week 10, learner progress, completion records or quiz attempts.
- All 14 lessons include objectives, explanation, practical work, acceptance criteria, debugging/checkpoint and resources.
- Report changed files, validation, broken links and unresolved assumptions.
