# OpenCode integration manifest — Week 10

## Package contents
- `gsoc_academy_week_10/week-10/`: seven daily lessons, `week.json`, `overview.md`, `README.md`, `revision.md`, `resources.md`, and `quiz-week-10.json`.

## Required integration behaviour
1. Inspect the live repository's existing Week 10 content, metadata, quiz, activity IDs and learner progress before editing.
2. Use this package as proposed content, adapting paths and metadata to the canonical application schema.
3. Preserve existing Week 10 week ID, activity IDs, quiz ID, question IDs and scoring conventions wherever canonical records already exist. Do not blindly overwrite package IDs.
4. Confirm global numbering before mapping Days 64–70. The expected sequence follows Week 8 Days 50–56 and Week 9 Days 57–63.
5. Replace content in place; do not create duplicate weeks, activities, quizzes or question banks.
6. Do not modify Weeks 1–9, learner progress, completion records or quiz attempts.
7. Inspect the Supabase-backed content loading/import path. Do not invent columns or bypass the canonical import mechanism.
8. Preserve the strict canonical week schema. If optional metadata is unsupported, keep the teaching policy in supported lesson/resource documents rather than adding unknown fields.
9. Do not perform the final full-platform testing cycle or production import unless explicitly requested. The user plans to test the complete academy after Week 10 is integrated.
10. Recheck official GSoC dates and policies before any future application action. Historical organisations are not confirmed 2027 participants.

## Acceptance checks
- Exactly 7 daily lessons integrated.
- Seven days, 90 minutes/day, global Days 64–70 (after confirming current programme numbering).
- Quiz matches the revised lessons; preserve canonical quiz/question IDs and pass threshold.
- No modifications to Weeks 1–9 or learner progress.
- All lessons include objectives, explanation, practical work, acceptance criteria, challenge and resources.
- Official dates and eligibility statements link to primary sources.
- No fabricated mentor interactions, issue activity, proposal submission or eligibility claims.
- Report changed files, validation and unresolved assumptions.
