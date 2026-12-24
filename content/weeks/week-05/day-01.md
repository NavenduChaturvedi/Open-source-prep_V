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
