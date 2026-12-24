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
