# GSoC Academy — Week 2 pack

## Contents
- `week-02/overview.md` — outcomes, schedule, assessment, setup and safety rules
- `week-02/day-01.md` … `day-07.md` — lecture-first daily lessons and labs
- `week-02/week.json` — structured week/day/activity metadata
- `week-02/quiz-week-02.json` — 21-question multiple-choice quiz with answer keys and explanations
- `week-02/revision.md` — command reference, recovery decision table and glossary

## Install
Copy the `week-02` folder into the academy's `content/weeks/` directory (or the equivalent location defined by the current app content contract).

## Compatibility note
This pack follows the same conceptual JSON shape used for the Week 1 handoff. The exact Phase 1 application schema/validator has not been independently inspected in this conversation, so `week.json` and quiz JSON may need a small field-name adjustment before the app ingests them. The Markdown lessons are standalone and ready to teach from. Do not change the curriculum content just to satisfy an assumed schema; adapt the metadata to the app's documented contract.

## Lab safety
All destructive-command practice is confined to disposable lab repositories. The lesson deliberately explains `reset --hard` without requiring the learner to execute it.


## Learning resources
See [week resources](week-02/resources.md) for curated lectures and documentation.
