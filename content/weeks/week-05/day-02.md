# Day 2 — Dependencies and project setup

## Today’s target
Make TaskForge understandable to a new contributor before they read every line of code.

## Lecture (45 min)

### 1. Application code, dependencies and development tools
Keep three ideas separate:
- **Your application**: TaskForge's own modules.
- **Runtime dependencies**: third-party packages required to run it.
- **Development dependencies**: tools used to test, lint or inspect it.

TaskForge currently needs only the Python standard library at runtime. pytest is a development dependency. Do not add a package just because a tutorial uses it.

A simple `requirements.txt` can contain pytest for this learning project. In a larger project, runtime and development requirements are often separated.

### 2. What project metadata is for
Python projects may use `pyproject.toml` to declare build-system and project metadata and configure tools. It is the modern standard configuration file, but it is not a requirement to add a build backend to every small script.

For this week's TaskForge, do not introduce a packaging backend or editable install unless there is a concrete need. A clean package directory, `__main__.py`, requirements file and README are enough.

### 3. Make the package runnable
A package can expose a command-line entry point through `__main__.py`:

```python
# taskforge/__main__.py
from taskforge.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

Then run:

```powershell
.\.venv\Scripts\python.exe -m taskforge --help
```

`python -m package_name` asks Python to execute the package's `__main__.py`. It avoids relying on a machine-specific script path.

### 4. Reproducibility is a hand-off test
A good setup section answers:
- Which Python version is expected?
- How do I create the environment?
- How do I install dependencies?
- How do I run the program?
- How do I run tests?
- Where is runtime data stored?

Avoid instructions like “install the stuff” or “run it in VS Code”. An editor is optional; the project should work from the terminal.

### 5. Inspect your dependency graph
Use:

```powershell
.\.venv\Scripts\python.exe -m pip list
.\.venv\Scripts\python.exe -m pip show pytest
```

For each dependency, know what it is used for. Remove packages that the project does not need.

## Guided practice (20 min)

1. Inspect your Week 4 project structure.
2. Ensure `python -m taskforge` (or the equivalent package command) launches the CLI.
3. Create/update `requirements.txt`.
4. Write a fresh-checkout setup section in README.
5. Verify every command in the README from the project root.

## Independent exercise (15 min)

Pretend a classmate has cloned TaskForge onto a Windows laptop with Python installed but no project environment. Write the exact commands they should run. Then check the commands line by line for assumptions about your own username, folder paths or preinstalled packages.

## Review / evidence (10 min)

Submit:
- a project tree;
- `requirements.txt`;
- the README setup instructions;
- the output of `python -m taskforge --help`.

## Exit check
Why is `python -m pip install ...` safer than blindly typing `pip install ...`?

## Expanded teaching module — Dependencies, metadata and onboarding

Separate application code, runtime dependencies and development dependencies. TaskForge can use the standard library at runtime while pytest is only needed for development. Every dependency adds installation, compatibility, security and maintenance costs; do not add one merely because a tutorial uses it.

`pyproject.toml` is the standard configuration file for Python packaging and many tools. It can declare build-system requirements, project metadata, dependencies and tool settings. It is not mandatory for every small script; add it when the project needs packaging metadata or consistent tool configuration. A requirements file lists dependencies; a lock file records a resolved set more precisely. These solve related but different problems.

The README is an onboarding interface. It should answer: what does the project do, which Python version is required, how to create the environment, install dependencies, run the CLI, run tests, find user data and understand known limitations. Exercise: ask someone to follow the README in a clean environment without helping. Record every ambiguity and improve the instructions.

## Deep dive — Dependencies are part of the project's interface

When someone clones TaskForge, the repository should tell them what is needed to run it. A dependency is an external package your code imports or invokes. A development dependency is used to build, test, lint or document the project but is not needed by an ordinary user running the application.

### Dependency versus standard library

`json`, `pathlib`, `argparse`, `logging` and `csv` ship with Python. You should not ask a user to install them with pip. `pytest` is an external package and belongs in the development/test setup. If TaskForge later uses Rich for terminal formatting, that would be a runtime dependency.

### Why project metadata exists

`pyproject.toml` is the modern configuration file used by Python packaging tools. It can describe project name, version, supported Python versions, dependencies and tool configuration. It is not just a place to dump every setting from every tool; keep it accurate and understandable.

A minimal example:

```toml
[project]
name = "taskforge"
version = "0.1.0"
description = "A small command-line task tracker"
requires-python = ">=3.11"
dependencies = []

[project.optional-dependencies]
dev = ["pytest>=8"]
```

This declares no third-party runtime dependency and one optional development extra. Exact version constraints should reflect tested compatibility, not arbitrary copying. For an application where reproducible deployments matter, use a lock or pinned environment workflow in addition to broad compatibility metadata.

### A package should have one obvious launch path

With `taskforge/__main__.py`, users can run:

```powershell
python -m taskforge --help
```

This is generally more reliable than telling users to run an internal file such as `python taskforge/cli.py`, because module execution establishes the package context correctly. Make sure `__main__.py` delegates to the CLI and does not duplicate business logic.

### Inspect what is installed

```powershell
python -m pip list
python -m pip show pytest
python -m pip check
```

`pip check` identifies incompatible installed dependency requirements. It does not prove that your application works; tests and actual workflows still matter.

### Write onboarding instructions as a testable sequence

A useful README includes prerequisites, clone/download steps, environment creation, dependency installation, application launch, test command and common troubleshooting. Ask a classmate to follow it in a fresh directory. Every step that requires private knowledge is a missing instruction.

**Exercise:** create `pyproject.toml`, install the development extra, run `python -m taskforge --help` and `python -m pytest`, then recreate the environment from scratch. Record the exact commands that worked on Windows PowerShell. Avoid adding a package merely because a tutorial uses it; every dependency adds maintenance and supply-chain surface.

## Assigned lecture and learning resources

- **Primary video library:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU). Use the environment and package-management lessons as conceptual support; do not copy an older tool choice blindly.
- **Official guide:** [Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/) and [Writing your `pyproject.toml`](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/).
- **Practice:** create metadata for TaskForge and install its development dependencies into the project's `.venv`.

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
