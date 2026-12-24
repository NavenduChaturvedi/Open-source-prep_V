# Day 7 — RepoShelf Integration and Weekly Assessment

**Target time:** 90 minutes

## Learning goals
- Integrate schema, database access, import, queries and export.
- Demonstrate the application from a clean state.
- Review correctness, safety, maintainability and documentation.
- Identify what you would improve next without scope creep.

## Build session (30 min)
Finish the end-to-end path:
1. Initialise the SQLite database.
2. Import a JSON or CSV export from Week 6.
3. List repositories with optional language/minimum-star filters.
4. Show language statistics.
5. Export a filtered report.

Example command interface (your exact CLI can differ):
```powershell
py -m reposhelf init
py -m reposhelf import-json exports/python-repositories.json
py -m reposhelf list --language Python --min-stars 100
py -m reposhelf stats
py -m reposhelf export-csv reports/python-repositories.csv --language Python
```

## Acceptance criteria
- [ ] Schema has appropriate primary/unique keys and constraints.
- [ ] Foreign keys are enabled if the schema uses them.
- [ ] All user values in SQL are parameterised.
- [ ] Import validates data and uses a transaction.
- [ ] Re-import does not create duplicate repository rows.
- [ ] A failed import cannot leave a partial batch.
- [ ] Queries include filtering, ordering, aggregation and (if applicable) joins.
- [ ] CSV export uses Python's `csv` module.
- [ ] Tests use temporary databases and do not require internet.
- [ ] README explains setup, commands, schema and design choices.

## Independent review (20 min)
Ask a classmate or use a fresh clone/temporary folder to follow your README. Record one confusing step and fix it. If no reviewer is available, follow your own instructions without relying on remembered commands.

## Weekly quiz (25 min)
Complete `quiz-week-07.json` without opening its answer key. Review explanations only after submission.

## Reflection (15 min)
Write:
- one schema decision you would defend;
- one bug a test caught;
- one query you found useful;
- one trade-off you made;
- one specific improvement for a future version.

## Evidence
Tag or commit a `week-07-complete` checkpoint. Include test output and a sample exported CSV (do not commit personal tokens or unnecessary large API dumps).

## Next week
Week 8 moves from building a small application to understanding an unfamiliar, real-world codebase.
