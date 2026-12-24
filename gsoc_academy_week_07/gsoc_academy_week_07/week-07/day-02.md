# Day 2 — Querying for Answers: Joins, Aggregates and Subqueries

**Target time:** 90 minutes

## Learning goals
- Write readable queries using filtering, ordering and aggregation.
- Combine related tables with joins.
- Use subqueries when they make the intent clearer.
- Understand `NULL` and common aggregate-query mistakes.

## Lecture (20 min)
### 1. Filtering and ordering
```sql
SELECT full_name, language, stars
FROM repositories
WHERE stars >= ?
ORDER BY stars DESC, full_name ASC
LIMIT ?;
```
The `?` placeholders are parameter markers. Values are supplied separately by the database driver.

### 2. Aggregation
```sql
SELECT COALESCE(language, 'Unknown') AS language,
       COUNT(*) AS repository_count,
       AVG(stars) AS average_stars,
       MAX(stars) AS top_stars
FROM repositories
GROUP BY language
HAVING COUNT(*) >= 2
ORDER BY average_stars DESC;
```
`WHERE` filters rows before grouping; `HAVING` filters groups after aggregation. `COUNT(*)` counts rows. `COUNT(column)` ignores `NULL` values.

### 3. Joins
If you implemented topics:
```sql
SELECT r.full_name, t.name AS topic
FROM repositories AS r
JOIN repository_topics AS rt ON rt.repository_id = r.id
JOIN topics AS t ON t.id = rt.topic_id
ORDER BY r.full_name, t.name;
```
An inner join returns matching rows. A left join preserves every row from the left table, including rows without a match.

### 4. Subqueries
Find repositories above the overall average:
```sql
SELECT full_name, stars
FROM repositories
WHERE stars > (SELECT AVG(stars) FROM repositories)
ORDER BY stars DESC;
```
A subquery is not automatically better than a join. Choose the form that communicates the relationship clearly and performs adequately.

### 5. NULL is not an ordinary value
Use `IS NULL` or `IS NOT NULL`, not `= NULL`. `AVG`, `SUM` and most aggregates ignore null values. Think carefully about what missing data means.

## Guided work (40 min)
Write and run these queries against a small test database:
1. Top 10 repositories by stars.
2. Repositories with no language recorded.
3. Count repositories per language, including unknown language.
4. Average stars per language, showing only groups with at least two repositories.
5. Repositories above the overall average star count.
6. If topics exist, list each topic and its repository count, including topics with zero repositories using a left join.

## Independent exercise (20 min)
Create `queries.sql` with five product-useful queries and a one-line explanation above each. Test empty tables, null language values, ties and duplicate topic associations.

## Exit check (10 min)
Explain the difference between `WHERE` and `HAVING`; when a left join is useful; and why `COUNT(*)` differs from `COUNT(language)` when language can be null.

## Evidence
Commit `queries.sql` and a screenshot or text output showing at least three queries running.

## References
- SQLite SELECT: https://www.sqlite.org/lang_select.html
- SQLite aggregate functions: https://www.sqlite.org/lang_aggfunc.html
