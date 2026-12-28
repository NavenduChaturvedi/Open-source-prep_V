# GSoC Academy content upgrade — Weeks 1–3

This bundle preserves the supplied week structure, daily filenames, existing lesson content, quiz JSON, templates and activity metadata. Each daily Markdown lesson now includes an expanded conceptual explanation, worked scenario, guided investigation, common mistakes, open-source relevance and teach-back prompt. Each week includes `resources.md` with curated lecture links, timestamps and official documentation.

## Integration notes
- Existing `week.json` and quiz files are retained unchanged to avoid breaking the current app's curriculum and assessment contracts.
- New `resources.md` files are additive. Link them from the week resource area in the app if resources are not already auto-discovered.
- Daily lesson filenames and headings remain stable; the deeper lesson is appended after the original lesson.
- Video links point to YouTube or official documentation. Recheck availability periodically.
- The PowerShell resources include Microsoft Learn video pages because some Microsoft-hosted lessons embed video rather than expose a standalone YouTube URL.

## Teaching standard
Use the lecture as a guided learning path: explain the mental model, demonstrate, predict output, run the command, inspect evidence, then ask the learner to teach it back. Avoid asking the learner to copy a command without understanding its effect.


## Explicit lecture-link placement for implementation
- Every daily lesson `day-01.md` through `day-07.md` in all three week folders now contains an `## Assigned lecture and learning resources` section. These are the canonical per-day links OpenCode should surface beside that lesson.
- Each week also retains `resources.md` as the complete week-level library and viewing plan. Use the URLs and focus notes exactly as supplied; do not invent replacements.
- Expected behaviour: render the Markdown links in the daily lesson and optionally render `resources.md` in the week resource area. Do not change quiz or activity schemas solely to display links.
