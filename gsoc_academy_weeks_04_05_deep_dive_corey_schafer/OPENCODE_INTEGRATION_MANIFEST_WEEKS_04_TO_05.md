# OpenCode integration manifest — Weeks 4–5 deep-dive revision

This package is a **content revision** of the previously supplied Weeks 4–5 package. It deepens the teaching material and replaces/clarifies lecture mapping. It is not a request to redesign the application.

## Read first

1. Read this manifest.
2. Read `REVISION_NOTES_WEEKS_04_TO_05.md`.
3. Import the two week folders using the same content convention already used for Weeks 1–3.

## Exact content changes

- All 14 daily Markdown lessons retain their original lesson material and now contain a longer `Deep dive` section with worked examples, reasoning, failure cases and practical exercises.
- All 14 daily lessons have an explicit `Assigned lecture and learning resources` section.
- The user's Corey Schafer playlist is linked directly in relevant lessons and in both weekly resource libraries. It is treated as a topic library, not as an instruction to watch all 158 videos.
- Direct video links are used only where the specific video was verified: Corey Schafer collections, exceptions, file objects, Windows venv, Corey unittest, and the freeCodeCamp pytest course.
- Week-level `resources.md` files provide a day-by-day lecture map and official documentation links.

## Integration requirements

- Replace the existing Week 4 and Week 5 Markdown content with the files in this package; do not append this revision to the earlier deep-dive revision, or duplicate sections will appear.
- Preserve the existing `week.json`, quiz JSON, activity IDs, lesson filenames, templates, navigation and assessment logic. No JSON schema change is required.
- Render all Markdown links as clickable external links. Preserve URLs exactly.
- Keep each `resources.md` available in the existing weekly resources UI.
- Do not invent additional video timestamps. Only the timestamps explicitly present in the files are approved.
- Do not claim that Corey Schafer's unittest video teaches pytest. The distinction is documented in the Week 5 resources.

## Verification checklist

- [ ] Exactly 14 daily lessons render.
- [ ] Every daily lesson contains exactly one `Deep dive` heading and one `Assigned lecture and learning resources` heading.
- [ ] Week 4 and Week 5 resource libraries render.
- [ ] All external links are clickable and preserve their destinations.
- [ ] Existing week navigation and quiz loading still work.
- [ ] Existing quiz questions and IDs are unchanged.
- [ ] No duplicate lesson sections were created by merging with the previous package.

Do not redesign unrelated application components.
