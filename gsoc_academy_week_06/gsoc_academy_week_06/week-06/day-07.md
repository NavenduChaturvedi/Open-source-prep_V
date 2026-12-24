# Day 7 — Build gh-explorer and weekly assessment

## Today’s target
Integrate the week's HTTP and API knowledge into a small, documented command-line tool.

## Integration briefing (30 min)

### Required commands

```powershell
py -m gh_explorer search "data visualization" --language Python --limit 10
py -m gh_explorer repo pallets/flask
py -m gh_explorer search "machine learning" --limit 30
```

Adapt command names if your implementation differs, but keep the interface discoverable with `--help`.

### Final acceptance checklist
- HTTP requests use a finite timeout.
- Headers identify the client and request JSON.
- Search uses query parameters, not manually concatenated URLs.
- Response status and JSON shape are checked.
- Repository fields tolerate missing/null optional values.
- Pagination respects the requested limit.
- Rate-limit messages inspect headers and do not retry aggressively.
- Optional token comes from `GITHUB_TOKEN`; no secrets are committed or logged.
- Tests mock the HTTP boundary and cover failures.
- README documents setup, commands, rate limits and authentication.

## Integration exercise (35 min)

Finish the project and create `QUALITY_REPORT.md` with:
1. Python version and setup commands;
2. example search and repository commands;
3. endpoint(s) used;
4. timeout and error-handling approach;
5. pagination strategy;
6. rate-limit handling;
7. test command and exact result;
8. one limitation you deliberately left out.

## Weekly quiz (25 min)
Complete `quiz-week-06.json`. Do not consult `revision.md` while answering. Review explanations after marking.

## Evidence to keep
- repository tree;
- README;
- one successful search output;
- one handled error example;
- test output;
- brief explanation of pagination and rate-limit handling.

## Exit check
Can you explain what happens from the moment gh-explorer sends a GET request until it displays a repository result?
