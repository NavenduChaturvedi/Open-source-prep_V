# Week 8, Day 4 — Environment and dependencies: reproduce the maintainer setup

**Global day:** 53  
**Session target:** 90 minutes  
**Goal:** Create a reproducible local development environment by following HTTPX's project-specific instructions, understanding dependency declarations and diagnosing setup failures safely.

## Learning objectives

By the end of this session, you can:

- Explain why a project's documented contributor workflow outranks generic setup advice.
- Isolate the project in a virtual environment using a supported Python interpreter.
- Distinguish runtime dependencies, build requirements, optional extras and development tooling.
- Read `pyproject.toml`, `requirements.txt` and project scripts to predict what installation changes.
- Diagnose common environment failures without randomly upgrading packages or weakening security settings.
- Write a reproducibility record that another learner can follow.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study environments, dependency declarations and HTTPX's documented workflow. |
| Exercise | 45 | Inspect metadata/scripts, prepare an isolated environment and run a focused smoke check. |
| Review | 15 | Record the environment, debug one controlled failure and complete the checkpoint. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Virtual environment:** an isolated Python installation with its own interpreter link and site-packages, so project tools do not pollute global Python.
- **Runtime dependency:** a package required for the installed library to import and work for users.
- **Build dependency:** a package required to build or install a distribution, such as the build backend declared under `[build-system]`.
- **Optional extra:** an additional dependency group installed only when a feature is requested, such as HTTP/2 support.
- **Development dependency:** tooling used to test, lint, type-check, build docs or release the project, not needed by ordinary library users.
- **Constraint / lock:** a declaration that limits or pins resolved versions. Broad ranges describe compatibility; exact pins describe a tested resolution.
- **Environment variable:** configuration supplied by the process environment; record names and purpose, never secret values.
- **Reproducibility record:** the documented combination of OS, shell, interpreter, dependency inputs, commands, commit and known deviations needed to recreate a state.

## 1. “It works on my machine” is not a setup guide

A repository's development environment is part of its engineering system. Python version, extras, dependency resolution, environment variables, system tools and local services all affect installation and tests. A successful `pip install` does not prove the full contributor workflow is ready.

Start with the project's own contribution guide. At the curriculum snapshot on **2026-12-28** (commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20`), `docs/contributing.md` describes:

- forking and cloning the repository;
- installing project dependencies with `scripts/install`;
- running tests with `scripts/test`, warning that the test suite starts local test servers on ports **8000** and **8001**;
- running formatting/linting with `scripts/lint` and checks with `scripts/check`;
- running documentation previews with `scripts/docs`;
- resolving CI failures classified into check/lint, docs and Python-version test job failures, with a **100% coverage threshold** in CI.

Follow the current guide in your checkout; these details can change.

## 2. Isolate and record the interpreter

Use a virtual environment so project dependencies do not pollute global Python. First inspect the supported range in `pyproject.toml`. At the checked snapshot it declares:

```toml
[project]
name = "httpx"
license = "BSD-3-Clause"
requires-python = ">=3.10"
dependencies = [
    "certifi",
    "httpcore==1.*",
    "anyio",
    "idna",
]
```

That means Python 3.10 or newer is required, and package installation depends on those four runtime distributions. The `certifi`, `httpcore`, `anyio` and `idna` details are observable metadata, not instructions to install versions by guesswork.

Create an isolated environment with a satisfying interpreter. On Windows PowerShell, one option is:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe --version
.\venv\Scripts\python.exe -m pip install --upgrade pip
```

On macOS or Linux:

```bash
python3.12 -m venv venv
./venv/bin/python --version
./venv/bin/python -m pip install --upgrade pip
```

If PowerShell activation is blocked by execution policy, do not weaken machine-wide security settings merely to activate a venv. Invoke `venv\Scripts\python.exe` directly with `-m` commands, or use a permitted shell. The project's `scripts/install` is a POSIX shell script; on Windows you can run it in Git Bash/WSL if available, or read it and mirror its steps with the equivalent `venv\Scripts\python.exe` commands after checking `requirements.txt`. Record any deviation from official instructions.

Before running an unfamiliar install script, read it. At the checked snapshot `scripts/install` creates a `venv` directory (unless running in GitHub Actions), upgrades pip and installs `requirements.txt`, using Python from `-p <path>` or `python3` by default. It modifies the local workspace by creating `venv`, which should remain untracked.

## 3. Understand dependency declarations

Dependency files answer different questions:

| File or section | What it declares | Why it matters |
| --- | --- | --- |
| `[build-system]` | Backend needed to build/install the distribution. | Missing build tools can fail installation before runtime dependencies resolve. |
| `[project].requires-python` | Supported Python range. | Using an older or unsupported interpreter produces misleading failures. |
| `[project].dependencies` | Runtime requirements for installed users. | Explains what must be available when code imports and runs. |
| `[project.optional-dependencies]` | Extras for features such as `brotli`, `cli`, `http2`, `socks` or `zstd`. | Optional features may raise import errors when their extra is absent. |
| `requirements.txt` | Development toolchain inputs used by the install workflow. | Typically includes test, lint, type-check, docs and coverage tools. |
| `scripts/check`, `scripts/test` | Commands maintainers actually run. | Shows which tools and thresholds define project quality gates. |

A lock file, if present, pins a resolved environment; a broad range declares compatibility. They are not interchangeable. Also check whether `requirements.txt` references the package itself in editable form or only lists tools; read the file rather than assuming.

When installation fails, classify before changing versions:

- interpreter version mismatch;
- network, proxy or package-index problem;
- missing compiler or system library;
- conflicting transitive dependency constraints;
- shell quoting, path or line-ending error;
- missing local service, port or environment variable;
- optional extra not installed.

Capture the complete error and the exact command that produced it. Changing several versions at once turns diagnosis into guesswork.

## 4. Reproducibility record

A useful setup record contains:

```text
Date (UTC):
Repository URL:
Commit SHA:
Operating system and architecture:
Shell:
Python executable and version:
Environment location:
Installation commands (exact):
Dependency input files and checksums or commit:
Environment variables required (names only):
Required local ports/services:
Focused smoke command and result:
Full check command and result (or why skipped):
Deviations from official guide:
Known limitations:
```

Never paste token values, cookies, private URLs or `.env` contents into the record. For this academy, HTTPX does not require live credentials for its mock-transport tests; if a test needs network or local server ports, say which.

## 5. A safe setup procedure for HTTPX

1. Read `docs/contributing.md`, `pyproject.toml`, `requirements.txt` and the relevant `scripts/*` files.
2. Check your Python version satisfies `>=3.10`.
3. Create and use an isolated `venv`.
4. Follow the documented install path, or a recorded platform-equivalent using the same requirements file.
5. Record interpreter, `pip freeze`, commit SHA and exact commands.
6. Run one narrow non-network test or a small probe first.
7. Inspect port use before interpreting bind errors; the guide warns about ports 8000 and 8001.
8. Run broader checks only after the focused check works, and record failures honestly.

A small import/probe command after installation could be:

```powershell
.\venv\Scripts\python.exe -c "import httpx, sys; print(sys.version); print(httpx.__version__)"
```

And a focused test could be:

```powershell
.\venv\Scripts\python.exe -m pytest tests/client/test_redirects.py::test_redirect_301 -q
```

On a POSIX shell with the documented wrapper ready, the equivalent is `scripts/test tests/client/test_redirects.py::test_redirect_301`. Note that `scripts/test` also runs `scripts/check` and coverage outside GitHub Actions, so read the script before running it and report what actually executes.

## 6. Common mistakes and debugging

- **Installing globally because activation failed.** Use the venv's Python executable directly; do not disable security policy.
- **Assuming `pip install httpx` sets up contributors.** It installs a published package, not necessarily the development toolchain or editable checkout.
- **Running Windows commands from a POSIX guide blindly.** `scripts/install` uses `/bin/sh` conventions. Use a compatible shell or mirror commands carefully.
- **Upgrading everything after one error.** Classify the failure first; preserve the ability to reproduce it.
- **Leaking environment values.** Record variable names and purpose only.
- **Confusing optional extras with broken core installs.** `http2=True` needs the `h2` extra; the error message and `pyproject.toml` optional dependencies explain it.
- **Ignoring test environment warnings.** Ports 8000/8001 conflicts and a missing development dependency in `tests/conftest.py` are setup issues, not automatically library defects.

**Debugging challenge:** deliberately run a test command from the wrong working directory or with the wrong interpreter (for example, system Python without development tools). Capture the exact error, classify it using the list above, return to the correct environment/directory and verify the focused test or probe runs. Do not “fix” it by randomly installing unrelated packages.

**Checkpoint:** why is recording `pip freeze` useful but insufficient as the only setup documentation? Mention at least Python version, interpreter path, install inputs, commands, OS/shell, ports and commit SHA.

## 7. Practical task: build and prove the environment

### Step 1 — Inspect before installing

Create `investigation/environment.md`. Record the repository commit, `docs/contributing.md` setup instructions, `pyproject.toml` runtime/build/optional dependency sections and the `scripts/install`/`scripts/test` behaviour you observe. Note platform differences you expect.

### Step 2 — Record the interpreter and inspect the existing state

Run and record:

```powershell
git rev-parse HEAD
py --list 2>$null
.\venv\Scripts\python.exe --version
.\venv\Scripts\python.exe -m pip --version
.\venv\Scripts\python.exe -m pip freeze
```

If you use macOS/Linux, substitute `python3.12` and `./venv/bin/python`. Capture the outputs in `investigation/commands-run.md`; redact anything sensitive.

### Step 3 — Reproduce the documented setup

Follow the current contributor guide for your platform. Start from a clean `venv` if practical. If you cannot use the `.sh` wrapper, create an equivalent environment using the requirements file and document the deviation exactly. Do not modify tracked repository files.

### Step 4 — Run the narrowest smoke check

Run the import probe and one focused test (for example the redirect test from Day 3). Save commands and outputs. If something fails, record the full error class/message and classify it before changing anything. Then try the smallest justified correction and re-run.

### Step 5 — Explain the toolchain

Add a table to `investigation/environment.md` classifying at least eight packages or declarations as runtime, build, optional-extra or development-only, with the file that supports each classification. Mention which command runs formatting/lint/type checks and whether ports 8000/8001 are relevant to the focused test.

## Acceptance criteria

- [ ] The environment record includes OS/shell, interpreter path and version, repository commit SHA, date, exact install commands and deviated steps.
- [ ] A fresh virtual environment was used, or the reason it could not be created is documented with the actual blocker.
- [ ] Runtime, build, optional and development dependencies are distinguished with file evidence.
- [ ] At least one focused smoke check ran and its exact command and result are recorded.
- [ ] The purpose of each install/check command is explained, including any warnings or skipped checks.
- [ ] No secrets, tokens or personal data appear in the record.

## Deliverables

- `investigation/environment.md` — reproducibility record, official-vs-actual workflow, dependency classification and limitations.
- Updated `investigation/commands-run.md` — exact commands, outputs and UTC timestamps.
- Optional `investigation/evidence/freeze.txt` — full dependency freeze from your isolated environment.
- A short debugging note explaining the controlled failure and its diagnosis.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — official development setup, test/check scripts and port warning.
- [HTTPX project metadata](https://github.com/encode/httpx/blob/master/pyproject.toml) — Python floor, dependencies, extras and tool configuration.
- [HTTPX requirements file](https://github.com/encode/httpx/blob/master/requirements.txt) — development dependency inputs used by the install script.
- [HTTPX scripts directory](https://github.com/encode/httpx/tree/master/scripts) — inspect install, test, check, lint and docs scripts.
- [HTTPX CI workflows](https://github.com/encode/httpx/tree/master/.github/workflows) — automated platform/version and check matrix.
- [Python `venv` documentation](https://docs.python.org/3/library/venv.html) — creating and using isolated environments.
- [Python packaging guide](https://packaging.python.org/en/latest/) — standards and project metadata guidance.
- [Python `venv` on Windows tutorial](https://www.youtube.com/watch?v=APOPm01BVrk) — optional video walkthrough of virtual environments on Windows.
- [pytest documentation](https://docs.pytest.org/en/stable/) — focused test invocation and fixtures.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the project's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- `investigation/environment.md`.
- Updated `investigation/commands-run.md` with interpreter, install and smoke-check evidence.
- Optional `investigation/evidence/freeze.txt`.
- Checkpoint answer explaining why a freeze file alone is incomplete.

## Reflection

1. Which setup step required a platform-specific decision, and how did you document it?
2. Which failure classification saved you the most time?
3. What would make your environment record reproducible on another machine?
