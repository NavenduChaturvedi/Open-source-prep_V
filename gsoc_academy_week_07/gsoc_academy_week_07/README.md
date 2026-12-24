# GSoC Academy — Week 7

## Databases, SQL and Python Integration

This pack contains seven 90-minute sessions, a practical mini-project, a 21-question weekly quiz, revision notes and curated official resources.

### Learning outcome
Build a small database-backed repository research catalogue. Import repository records exported by the Week 6 GitHub API Explorer, store them in SQLite, query them with SQL, and export useful reports.

### Prerequisites
- Basic SQL and relational database concepts (you have already studied DBMS).
- Python functions, modules, files, JSON and CSV.
- Week 6's `gh-explorer` project, or a JSON/CSV file containing repository records.

### Suggested workflow
1. Extract this folder into your academy's `content/weeks/` directory.
2. Run the content validator and adapt metadata only if the local contract requires it.
3. Complete one day per study session. Keep the code in a separate project directory.
4. Save your SQL queries, tests and README as evidence.

### Project: RepoShelf
A small CLI-backed SQLite catalogue for GitHub repositories. It should:
- create a sensible relational schema;
- import repository JSON/CSV safely and repeatably;
- query/filter/sort records using SQL;
- use parameterised queries;
- handle transactions and integrity errors;
- export a CSV report;
- include tests for database behaviour.

### Important
The Markdown lessons are the teaching source of truth. The JSON metadata follows the academy's current assumed week/activity format; validate it against the local content loader before marking the week `ready`.
