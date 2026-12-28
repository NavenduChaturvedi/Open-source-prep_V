# Day 1 — A reproducible Python environment

## Today’s target
Make TaskForge run from an isolated environment and understand exactly which interpreter and packages are being used.

## Lecture (45 min)

### 1. Why isolation matters
A Python installation can serve many projects. If every project installs packages globally, versions can conflict: Project A may require one version while Project B expects another. A virtual environment gives a project its own package installation directory while using a base Python interpreter.

A virtual environment is not a container and does not bundle Python itself. It isolates installed packages and provides environment-specific executables.

### 2. Create and inspect `.venv`
From the TaskForge root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip --version
```

You can activate it:

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip --version
deactivate
```

If PowerShell blocks activation scripts, you can avoid changing execution policy by invoking `.venv\Scripts\python.exe` directly. Activation is convenience, not magic.

Check which interpreter is running:

```powershell
python -c "import sys; print(sys.executable); print(sys.prefix); print(sys.base_prefix)"
```

Inside a venv, `sys.prefix` normally differs from `sys.base_prefix`.

### 3. Install dependencies into the right interpreter
Prefer:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pip show pytest
.\.venv\Scripts\python.exe -m pip list
```

Using `python -m pip` ties pip to that exact Python. A bare `pip` command can accidentally point elsewhere.

### 4. Record dependencies
For this week's simple project, use `requirements.txt`:

```text
pytest>=8,<10
```

Then install with:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

This is a practical dependency declaration, not a perfect lockfile. Version ranges express compatibility intent; a fully locked environment is a later concern. Do not dump every transitive package from `pip freeze` into the file without understanding why it is there.

### 5. Ignore machine-local files
At minimum, `.gitignore` should exclude:

```gitignore
.venv/
__pycache__/
.pytest_cache/
*.py[cod]
data/
.env
```

Only ignore `data/` if it contains runtime/user data. If you want to track sample data, keep it in a separate fixtures directory.

## Guided practice (20 min)

1. Create or verify `.venv`.
2. Install pytest using that environment's Python.
3. Run `python -c "import sys; print(sys.executable)"` from the environment.
4. Run `python -m pip show pytest`.
5. Add the appropriate ignore entries.
6. Run `git status --short` and confirm `.venv` is not listed.

## Independent exercise (15 min)

Write a short `ENVIRONMENT.md` or add a README section explaining:
- how to create the environment;
- how to install dependencies;
- how to run TaskForge and tests;
- how to invoke the venv interpreter without activation.

Then deliberately run `py -m pip show pytest` and compare it with the venv command. Explain why they may show different results.

## Review / evidence (10 min)

Capture or record:
- the venv interpreter path;
- pytest version;
- `git status --short`;
- your explanation of venv vs base Python.

## Exit check
Can you explain why a virtual environment is not the same thing as a separate Python installation?

## Expanded teaching module — Reproducible Python environments

A virtual environment isolates a project's installed packages and provides its own Python/pip entry points. It is not a container and does not normally bundle a wholly independent Python installation. Isolation prevents one project's dependency upgrade from unexpectedly breaking another.

On Windows PowerShell, create and inspect it with:

```powershell
py --version
py -0p
py -m venv .venv
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
.\.venv\Scripts\python.exe -m pip --version
```

Activation is convenience: it adjusts the current shell's PATH. It is not required; calling the environment interpreter by explicit path is reliable and avoids PowerShell activation-policy friction. Always use `python -m pip` and `python -m pytest` with the same interpreter. Add `.venv/` to `.gitignore`; commit dependency declarations, never the machine-specific environment. Exercise: delete and recreate the environment using only documented steps and prove the app and tests still run.

## Deep dive — A virtual environment makes the interpreter explicit

A Python project depends on more than source files. It also depends on the Python interpreter and installed package versions. If two projects share one global package directory, upgrading a dependency for one project can break the other. A virtual environment gives a project its own package installation area and command entry points.

### The interpreter is the source of truth

On Windows, `python`, `py`, and an activated `.venv` may refer to different interpreters. Do not guess which one is running:

```powershell
py -0p
py --version
py -m venv .venv
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
.\.venv\Scripts\python.exe -m pip --version
```

The printed `sys.executable` path proves which interpreter executed the command. Use that interpreter to run pip and tests. This avoids the common situation where `pip install pytest` installs into one Python while a different Python runs the project and reports `No module named pytest`.

### Activation is convenience, not magic

Activating a virtual environment adjusts the current shell's PATH so `python` and `pip` resolve to the environment. It does not permanently change Windows, and it is not required. You can always invoke `.\.venv\Scripts\python.exe` directly. If PowerShell blocks the activation script, do not weaken machine-wide security settings just to proceed; use the explicit interpreter path or follow the official activation guidance for the current shell policy.

### Install and record dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pip freeze
```

`pip freeze` reports installed distributions and versions; it is useful for a simple pinned environment snapshot. It is not automatically a carefully designed dependency specification. For a small project, maintain a deliberate requirements file or `pyproject.toml` as appropriate, and distinguish runtime dependencies from development tools such as pytest.

### What belongs in Git?

Commit source code, tests, README instructions and dependency declarations. Do not commit `.venv/`: it contains platform-specific executables and installed files that can be recreated. Add it to `.gitignore`:

```gitignore
.venv/
__pycache__/
.pytest_cache/
*.py[cod]
```

### The hand-off test

A reproducible project should work for someone who did not create the environment. The real test is not “it works on my laptop.” It is:

1. Clone or copy the repository into a clean directory.
2. Create a fresh virtual environment.
3. Install dependencies using only the documented instructions.
4. Run the application and tests.
5. Confirm no undocumented global package is required.

**Common mistake:** treating activation as proof that the right interpreter is being used. Print `sys.executable` and use `python -m pip` / `python -m pytest` with that interpreter. That removes ambiguity.

## Assigned lecture and learning resources

- **Primary video:** [Corey Schafer — VENV on Windows](https://www.youtube.com/watch?v=APOPm01BVrk) (direct video; create, activate, inspect and remove a virtual environment).
- **Supplementary playlist:** [Corey Schafer — Python Tutorials](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) — use the **Pipenv / virtual environment** material only as a comparison; TaskForge uses built-in `venv`.
- **Reference:** [venv documentation](https://docs.python.org/3/library/venv.html).

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
