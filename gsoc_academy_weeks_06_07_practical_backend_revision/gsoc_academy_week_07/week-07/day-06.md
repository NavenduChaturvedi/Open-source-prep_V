# Week 7, Day 6 — Database security and safe transport

**Session target:** 90 minutes  
**Goal:** Protect the boundary between untrusted input, SQL execution and network communication.

## Learning route

- 10 min — Read the concepts and annotate unfamiliar terms.
- 20 min — Work through the example by hand before running it.
- 35 min — Complete the practical task and change at least one variable.
- 15 min — Debug or inspect the result; capture evidence.
- 10 min — Write the checkpoint answer in your own words.

## SQL injection is a boundary failure

SQL injection happens when untrusted input is treated as part of SQL syntax rather than as data. The classic mistake is building a query by concatenating a user-provided value into the SQL string. The attacker can alter the meaning of the query because data and executable SQL have been mixed together.

The primary defence is parameterized queries: keep SQL structure fixed and bind user values separately. SQLAlchemy expressions normally do this for values. The same principle applies to raw SQL: use bound parameters, not string formatting.

```python
# Unsafe: never construct a query this way
sql = f"SELECT * FROM repositories WHERE owner = '{owner}'"

# Safer SQLAlchemy expression
stmt = select(Repository).where(Repository.owner == owner)
```

Parameter markers represent values, not table names or SQL keywords. If a user can choose a sort column, map their choice to a small allow-list of application-owned column expressions. Do not interpolate arbitrary text into `ORDER BY`.

Input validation still matters for correctness: validate lengths, formats, allowed sort directions and pagination bounds. But validation is not a substitute for parameterization. Escaping by hand is error-prone. Use the database library's parameter binding.

## Least privilege and secret handling

The application database account should have only the permissions it needs. Separate development and production credentials. Never commit secrets or print API tokens in logs. Avoid returning raw database exceptions to clients because they can reveal table names, SQL statements or internal paths. Log enough context for diagnosis without logging passwords, tokens or private user data.

## HTTPS protects data in transit

HTTP is an application protocol. HTTPS is HTTP carried over TLS, which provides encryption in transit and helps authenticate the server through certificate validation. It protects against passive observation and many forms of tampering on the network, but it does not fix SQL injection, weak authorization or a compromised endpoint. Encryption in transit and security at rest are different controls.

A client should validate certificates rather than disabling verification to “fix” a certificate error. In Python Requests, do not set `verify=False` in production code. Certificate warnings are evidence to investigate, not an annoying popup to silence.

## Threat-model exercise

For RepoExplorer, list assets (GitHub token, saved repository metadata, user bookmarks), trust boundaries (CLI input, HTTP request, external API, database), and likely failure modes. For each, propose one control: parameterized query, input validation, least privilege, secret manager/environment variable, TLS verification, safe logging, or access control.

**Checkpoint:** explain why parameterization is stronger than trying to remove “bad characters,” and why HTTPS does not prevent SQL injection.

## Assigned lecture and learning resources

- [OWASP — SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) — Parameterized queries and safe query construction.
- [MDN — HTTPS](https://developer.mozilla.org/en-US/docs/Glossary/HTTPS) — TLS-protected HTTP overview.
- [OWASP — Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html) — Practical TLS configuration principles.

## Evidence to submit

- A working code sample, query, diagram or written analysis appropriate to this lesson.
- One screenshot or copied terminal/query-plan output showing what was actually tested.
- A short explanation of one bug, misconception or trade-off discovered.

## Reflection

1. What did you understand before the lesson that you would now explain differently?
2. What did you test rather than merely assume?
3. What question remains unanswered?


## Practical lab — secure the application's data boundary

Work only against a disposable local database. The goal is to demonstrate safe handling, not to run destructive payloads against real systems.

1. Add a search endpoint that accepts a repository name. Use SQLAlchemy expressions or bound parameters; never concatenate user input into SQL syntax.
2. Add tests with quotes, wildcard characters, empty input, very long input and unexpected types. Confirm they are treated as data and validation errors, not executable SQL.
3. Search the code for hard-coded tokens and credentials. Move configuration to environment variables and ensure `.env` is ignored by Git.
4. Ensure outbound HTTPS certificate verification remains enabled. Do not add `verify=False` as a workaround.
5. Ensure errors returned to clients do not expose stack traces, SQL statements, file paths or secrets. Keep diagnostic detail in server-side logs.
6. Add a test proving that invalid input receives a controlled 400 response.

**Deliverable:** secure search route, input-validation tests, configuration checklist and a brief threat-model note naming assets, trust boundaries and mitigations.
