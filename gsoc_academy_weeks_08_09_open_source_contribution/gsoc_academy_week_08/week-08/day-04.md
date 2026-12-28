# Week 8, Day 4 — Environment and dependencies: reproduce the maintainer setup

**Global day:** 53  
**Session target:** 90 minutes  
**Goal:** Create a reproducible local development environment by following project-specific instructions and diagnosing setup failures safely.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. “It works on my machine” is not a setup guide

A repository's development environment is part of its engineering system. Python version, optional extras, dependency resolution, environment variables, operating-system tools and local services can all affect test results. A successful `pip install` does not prove that the full contributor workflow is ready.

Start with the project's own contribution guide. HTTPX documents a development installation workflow and wrapper scripts for testing, linting and documentation. Follow the current guide exactly; do not substitute a command from an old blog post. The repository's `pyproject.toml` is the authority for declared metadata and tool configuration, while the guide explains the intended workflow.

## 2. Isolate and record the environment

Use a virtual environment so project dependencies do not pollute global Python. Record:

```bash
python --version
python -m pip --version
python -m pip freeze
 git rev-parse HEAD
```

Create the environment using the Python interpreter that satisfies the project's declared minimum. On Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

If PowerShell activation is blocked by policy, do not weaken machine-wide security settings just to activate a venv. Invoke `.venv\Scripts\python.exe` directly or use a permitted shell. On macOS/Linux, the activation script is `.venv/bin/activate`.

HTTPX's contribution guide describes its install script. Inspect the script before running it: know what it installs and whether it changes local files. Execute commands from the repository root and capture output. Never run an unfamiliar script with administrator privileges merely because a README says so.

## 3. Understand dependency declarations

A project may declare build-system requirements, runtime dependencies, optional extras and development tooling separately. These lists serve different audiences. A lock file, if present, pins a resolved environment; a broad requirement range declares compatibility. A package can import successfully while optional features remain unavailable.

When a dependency install fails, classify the failure before changing versions:
- Interpreter version mismatch.
- Network or package-index failure.
- Native compiler/system-library requirement.
- Conflicting dependency constraints.
- Shell script or path assumption.
- Missing environment variable or local service.

Capture the full error and the command that produced it. Do not randomly upgrade every dependency. That changes the experiment and can make the failure harder to reproduce.

## 4. Reproducibility record

Record OS, shell, Python version, Git SHA, install command, environment variables required (names only; never values for secrets), test command and known external requirements. Note any deviation from official instructions. A good setup guide separates “required” from “optional”.

## 5. Practical setup lab

Set up HTTPX using its official contributor instructions. Run the narrowest smoke test, then the documented test command only after inspecting the guide's warnings. The project guide notes that its test suite starts local test servers on ports 8000 and 8001; check for port conflicts before interpreting bind errors as code defects.

**Acceptance criteria:** another learner on a compatible machine can reproduce your environment from your notes. You can explain the purpose of each install command and identify which dependencies are runtime versus development-only.

**Debugging challenge:** deliberately run the test command from the wrong working directory or with the wrong interpreter, observe the failure, and diagnose it. Restore the expected environment and verify the test command runs.

**Checkpoint:** why is recording `pip freeze` useful but insufficient as the only setup documentation?

## Assigned resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study codebase.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — follow project-specific contribution policy and developer workflow.
- [HTTPX documentation](https://www.python-httpx.org/) — official user-facing behaviour and API reference.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — platform workflow and issue/PR basics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — community practices and communication.
- [Git documentation](https://git-scm.com/docs) — reference for commands and concepts used in this lesson.

**Resource rule:** repository branches and docs evolve. Record the commit SHA used for source inspection and prefer the project's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one.

## Evidence to submit

- A concise artifact appropriate to this lesson (map, trace, test, report or PR draft).
- Exact repository commit SHA and commands used.
- At least one piece of direct evidence: test output, source path/symbol, Git diff or reproduction output.
- A short note separating observed facts, interpretations and unresolved questions.

## Reflection

1. What did you verify rather than assume?
2. What would a maintainer or another learner need to reproduce your result?
3. What remains uncertain, and what is the next smallest investigation?
