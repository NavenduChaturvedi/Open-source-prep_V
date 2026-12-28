# GSoC Academy — Week 5

## Practical Python Engineering: make TaskForge reliable

This pack is designed for **7 sessions × 90 minutes**. It builds directly on Week 4's TaskForge CLI project. Do not start a fresh project: improve the one already built.

### Learner assumptions
You can write basic Python, use collections/functions/modules, handle JSON and CSV, and run a CLI application. You have already built TaskForge v1.

### Setup
Work inside your existing TaskForge repository. Use PowerShell on Windows.

```powershell
cd path\to\taskforge
py --version
py -m venv .venv
.\.venv\Scripts\python.exe -m pip --version
```

If your Week 4 project already has a working `.venv`, reuse it. Do not create nested virtual environments.

Install pytest into the project environment:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest --version
```

### Daily rhythm
Most days: 45 minutes lecture and worked examples, 35 minutes practical work, 10 minutes review/evidence. Day 7 reserves 25 minutes for the weekly quiz.

### Project outcome
By the end of this week, TaskForge should have:
- a reproducible local development environment;
- clear dependency and project setup instructions;
- separated CLI, domain logic and persistence responsibilities;
- useful, appropriately scoped logging;
- tests for core behaviour, edge cases and failures;
- a README that lets another person install, run and test it.

### Important working rule
Keep TaskForge small. Do not add a database, web framework, async code, dependency-injection framework, or elaborate packaging machinery. Engineering quality comes from clarity and repeatability, not the number of tools installed.

### Files
- `overview.md`: outcomes and project acceptance criteria.
- `day-01.md` … `day-07.md`: complete session material.
- `revision.md`: compact reference and glossary.
- `quiz-week-05.json`: 21-question assessment.
- `week.json`: canonical GSoC Academy content metadata.

The JSON follows the content contract described by the academy's `content/README.md`: global day numbering, `minutes`, `file`, canonical quiz question fields and stable activity IDs.
