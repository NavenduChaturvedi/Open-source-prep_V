# OpenCode integration manifest — Weeks 1–3

The per-day lecture URLs are embedded directly in each daily Markdown file under `## Assigned lecture and learning resources`.

## Canonical lesson and resource files

| Week | Day | Lesson file | Week library |
|---|---:|---|---|
| 1 | 1 | `gsoc_academy_week_01/week-01/day-01.md` | `gsoc_academy_week_01/week-01/resources.md` |
| 1 | 2 | `gsoc_academy_week_01/week-01/day-02.md` | `gsoc_academy_week_01/week-01/resources.md` |
| 1 | 3 | `gsoc_academy_week_01/week-01/day-03.md` | `gsoc_academy_week_01/week-01/resources.md` |
| 1 | 4 | `gsoc_academy_week_01/week-01/day-04.md` | `gsoc_academy_week_01/week-01/resources.md` |
| 1 | 5 | `gsoc_academy_week_01/week-01/day-05.md` | `gsoc_academy_week_01/week-01/resources.md` |
| 1 | 6 | `gsoc_academy_week_01/week-01/day-06.md` | `gsoc_academy_week_01/week-01/resources.md` |
| 1 | 7 | `gsoc_academy_week_01/week-01/day-07.md` | `gsoc_academy_week_01/week-01/resources.md` |
| 2 | 1 | `gsoc_academy_week_02/week-02/day-01.md` | `gsoc_academy_week_02/week-02/resources.md` |
| 2 | 2 | `gsoc_academy_week_02/week-02/day-02.md` | `gsoc_academy_week_02/week-02/resources.md` |
| 2 | 3 | `gsoc_academy_week_02/week-02/day-03.md` | `gsoc_academy_week_02/week-02/resources.md` |
| 2 | 4 | `gsoc_academy_week_02/week-02/day-04.md` | `gsoc_academy_week_02/week-02/resources.md` |
| 2 | 5 | `gsoc_academy_week_02/week-02/day-05.md` | `gsoc_academy_week_02/week-02/resources.md` |
| 2 | 6 | `gsoc_academy_week_02/week-02/day-06.md` | `gsoc_academy_week_02/week-02/resources.md` |
| 2 | 7 | `gsoc_academy_week_02/week-02/day-07.md` | `gsoc_academy_week_02/week-02/resources.md` |
| 3 | 1 | `gsoc_academy_week_03/week-03/day-01.md` | `gsoc_academy_week_03/week-03/resources.md` |
| 3 | 2 | `gsoc_academy_week_03/week-03/day-02.md` | `gsoc_academy_week_03/week-03/resources.md` |
| 3 | 3 | `gsoc_academy_week_03/week-03/day-03.md` | `gsoc_academy_week_03/week-03/resources.md` |
| 3 | 4 | `gsoc_academy_week_03/week-03/day-04.md` | `gsoc_academy_week_03/week-03/resources.md` |
| 3 | 5 | `gsoc_academy_week_03/week-03/day-05.md` | `gsoc_academy_week_03/week-03/resources.md` |
| 3 | 6 | `gsoc_academy_week_03/week-03/day-06.md` | `gsoc_academy_week_03/week-03/resources.md` |
| 3 | 7 | `gsoc_academy_week_03/week-03/day-07.md` | `gsoc_academy_week_03/week-03/resources.md` |

## Required integration behaviour
1. Preserve all existing week/day paths and activity IDs.
2. Render each daily lesson’s `Assigned lecture and learning resources` Markdown section in that lesson.
3. Keep each `resources.md` available as the week-level library.
4. Do not move links into quiz JSON or alter quiz questions.
5. Use URLs and viewing instructions verbatim; do not fabricate video IDs, timestamps or replacement resources.
6. External links should open safely in a new tab/window where supported.
7. If Markdown links are unsupported, fix the renderer generically rather than hardcoding these 21 days.
8. Test all 21 lesson routes and confirm the resource section is visible; verify quizzes and activity navigation still work.
