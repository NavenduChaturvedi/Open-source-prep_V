# Day 5 — JSON/CSV Imports, Validation and Export

**Target time:** 90 minutes

## Learning goals
- Parse JSON and CSV without confusing parsing with validation.
- Validate required fields and normalise optional values.
- Make imports repeatable and atomic.
- Export query results with stable headers and encoding.

## Lecture (20 min)
### 1. Parsing is not validation
A JSON file can be syntactically valid and still contain unusable data. Validate:
- `full_name`: non-empty string in the expected `owner/repo` shape;
- `stars`, `forks`, `open_issues`: non-negative integers (booleans should not accidentally pass as integers);
- `html_url`: non-empty string;
- `language`, `description`, `updated_at`: optional and nullable.

Do not trust input merely because it came from your own Week 6 tool.

### 2. Normalise at the boundary
Convert API objects into one internal record shape. Handle absent keys explicitly. Reject malformed records with a useful message that identifies the record, but avoid printing secrets or dumping huge raw payloads.

### 3. Atomic, idempotent import
- Parse and validate records.
- Start a transaction.
- Insert/update all valid records.
- Commit only when the batch succeeds.
- Roll back on failure.
Choose whether one bad record rejects the entire batch or is skipped with a clear report. For this week's project, default to rejecting the batch so the behaviour is predictable.

### 4. CSV export
Use Python's `csv` module. Open CSV output with `newline=""` and a deliberate encoding such as UTF-8. Choose explicit column order and header names. Do not build CSV by joining strings with commas; descriptions can contain commas, quotes and newlines.

## Guided work (40 min)
1. Load a Week 6 JSON export.
2. Write a normalisation/validation function.
3. Import the batch in one transaction using parameterised SQL and an upsert policy.
4. Export a filtered query to CSV.
5. Test empty input, missing fields, negative stars, wrong types, duplicate records and descriptions containing commas/newlines.

## Independent exercise (20 min)
Add `reposhelf import-json path` and `reposhelf export-csv path --language Python` to your CLI, or implement equivalent functions if your CLI is not ready.

## Exit check (10 min)
What is the difference between parsing and validation? Why should CSV be written with the `csv` module? What does idempotent import mean in RepoShelf?

## Evidence
Commit importer/exporter code and tests using temporary files.

## References
- Python JSON: https://docs.python.org/3/library/json.html
- Python CSV: https://docs.python.org/3/library/csv.html
- Python pathlib: https://docs.python.org/3/library/pathlib.html
