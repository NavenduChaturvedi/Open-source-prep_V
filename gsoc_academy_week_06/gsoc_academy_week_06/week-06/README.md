# GSoC Academy — Week 6

## HTTP, APIs and the GitHub API Explorer

Seven 90-minute sessions. This week extends the TaskForge engineering work into networked programming: understand HTTP, consume a REST API, handle real-world response behaviour, and build a small GitHub repository explorer.

### Prerequisites
- Week 4 Python skills and Week 5 project structure, virtual environments, logging and pytest.
- Comfortable with dictionaries, lists, functions, exceptions, JSON and command-line arguments.
- A GitHub account is useful but not required for unauthenticated public repository queries.

### Project
Build `gh-explorer`, a Python CLI that searches public GitHub repositories and displays useful metadata. It should handle HTTP errors, timeouts, pagination, rate limits and optional authentication safely.

### Install
Inside the existing project environment (or a new project environment):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install requests pytest
```

Do not create a nested venv if reusing an existing project. Keep secrets out of source control.

### Daily rhythm
Days 1–6: 45 minutes lecture, 35 minutes practical work, 10 minutes review.
Day 7: 30 minutes integration briefing, 35 minutes integration, 25 minutes quiz.

### Scope discipline
Use GitHub's public REST API. Do not scrape HTML, build a web frontend, or create a general-purpose API framework. Avoid storing personal access tokens in code, command history or Git. Unauthenticated access is enough for the first working version.
