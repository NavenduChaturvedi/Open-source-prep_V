# Week 5 — Python engineering, environments, debugging and tests

## Your requested core lecture library

[Corey Schafer — Python Tutorials (158-video playlist)](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU)

Use this as a curated reference, not as a requirement to watch every video. Week 5 also uses a focused pytest course because Corey Schafer's well-known unit-testing video teaches the standard-library `unittest` module, while this curriculum's practical exercises use `pytest`.

## Day-by-day viewing map

| Day | Watch | Why it is assigned |
|---|---|---|
| 1 | [Corey Schafer — VENV on Windows](https://www.youtube.com/watch?v=APOPm01BVrk) | Creating and using isolated Python environments |
| 2 | Corey playlist: environment / package-management topics; then official packaging guide | Understand project metadata and dependency declarations |
| 3 | Corey playlist: debugging / development-environment topics; [VS Code debugging guide](https://code.visualstudio.com/docs/python/debugging) | Reproduce, inspect and isolate failures |
| 4 | [Logging Basics](https://www.youtube.com/watch?v=-ARI4Cz-awo) and [Logging Advanced](https://www.youtube.com/watch?v=jxmzY9soFXg) | Levels, formatting and useful diagnostic records |
| 5 | [freeCodeCamp — Pytest Tutorial](https://www.youtube.com/watch?v=cHYq1MRoyI0): 00:06:06 tests; 00:29:49 fixtures; 00:41:10 parametrization; 00:55:24 mocking | Directly matches pytest exercises |
| 6 | Revisit pytest: fixtures, parametrization and mocking; [Corey Schafer unittest video](https://www.youtube.com/watch?v=6tNS--WetLI) as supplementary testing concepts | Test design, isolation and regression testing |
| 7 | Targeted review only | Integrate TaskForge v2 and run release checks |

## Important distinction: unittest vs pytest

Corey Schafer's [Unit Testing Your Code with the unittest Module](https://www.youtube.com/watch?v=6tNS--WetLI) is a useful explanation of why unit tests matter and how to structure them. It teaches `unittest`, not `pytest`. The freeCodeCamp pytest course and official pytest documentation are the direct references for the API used in TaskForge.

## Official references

- [venv](https://docs.python.org/3/library/venv.html)
- [Installing packages](https://packaging.python.org/en/latest/tutorials/installing-packages/)
- [Writing pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
- [Python debugger](https://docs.python.org/3/library/pdb.html)
- [VS Code Python debugging](https://code.visualstudio.com/docs/python/debugging)
- [Logging HOWTO](https://docs.python.org/3/howto/logging.html)
- [pytest getting started](https://docs.pytest.org/en/stable/getting-started.html)
- [pytest fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [pytest parametrization](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- [pytest tmp_path](https://docs.pytest.org/en/stable/how-to/tmp_path.html)

## How to study this week

Read → watch the assigned section → reproduce → break something deliberately → diagnose it → write a regression test. Do not mark a video complete just because it played in the background. The evidence is the working environment, useful logs, tests and a reproducible TaskForge setup.
