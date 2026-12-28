# Revision notes — Weeks 4–5 deep-dive

## Why this revision exists
The earlier version was still too concise for independent learning. This revision expands each of the 14 daily lessons into a teach-through module: conceptual explanation, worked examples, reasoning about design trade-offs, common failure modes and practical exercises. It also makes the user's Corey Schafer playlist a first-class resource while avoiding an unrealistic assignment to watch all 158 videos.

## Lecture-source decisions
The supplied playlist is titled **Python Tutorials** by Corey Schafer and contains 158 videos. It is broad enough to support much of Weeks 4–5. Direct links are attached only where the individual video was independently identified. For other topics, the lesson names the exact playlist topic to select and links the playlist itself; no unverified video IDs or timestamps are fabricated.

Week 5 uses a focused freeCodeCamp pytest course because the Corey Schafer unit-testing video covers `unittest`, not `pytest`. The material explicitly labels it supplementary to avoid confusing the two frameworks.

## Files changed
- `gsoc_academy_week_04/week-04/day-01.md` through `day-07.md`
- `gsoc_academy_week_04/week-04/resources.md`
- `gsoc_academy_week_05/week-05/day-01.md` through `day-07.md`
- `gsoc_academy_week_05/week-05/resources.md`
- `OPENCODE_INTEGRATION_MANIFEST_WEEKS_04_TO_05.md`

## Files intentionally preserved
All `week.json`, quiz JSON, README, overview, revision and other non-target content are copied unchanged from the previous Weeks 4–5 package.

## Validation performed
- Confirmed 14 daily Markdown files.
- Confirmed one deep-dive section and one lecture-resource section in every daily file.
- Confirmed every lesson includes the supplied Corey Schafer playlist URL or a direct relevant lecture plus the playlist where applicable.
- Confirmed original JSON files are byte-for-byte unchanged from the prior package.

Additional direct Corey Schafer videos verified and linked for dictionaries, functions, variable scope, CSV, generators and logging.
