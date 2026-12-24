# Day 4 — Dependencies, Configuration, Build and Tooling

**Target time:** 90 minutes

## Learning goals
- Identify runtime and development dependencies.
- Understand how the project is installed, configured and built.
- Locate environment-variable and configuration handling.
- Distinguish source files from generated artifacts.

## Lecture (20 min)
### 1. Dependency manifests
Depending on the ecosystem, inspect files such as:
- Python: `pyproject.toml`, `requirements*.txt`, lock files;
- JavaScript: `package.json`, lock files;
- Rust: `Cargo.toml`, `Cargo.lock`;
- Go: `go.mod`, `go.sum`;
- Java: `pom.xml`, Gradle files.

Find direct dependencies, development tools, supported versions and optional extras. A lock file and a dependency declaration serve related but different purposes.

### 2. Configuration flow
Find:
- defaults;
- config files;
- environment-variable reads;
- command-line overrides;
- secret handling;
- validation and failure messages.

Never copy secrets into notes or screenshots. Record variable names and where they are read, not their values.

### 3. Build and quality commands
Identify commands for:
- install/setup;
- formatting;
- linting/type checking;
- tests;
- build/package;
- docs.

Read the scripts and CI workflow to confirm what maintainers actually run.

### 4. Generated files
Know what should be edited and what is generated. Do not hand-edit generated output unless the project explicitly requires it. Check `.gitignore` and build configuration.

## Guided work (40 min)
1. Find the primary dependency manifest and lock file, if present.
2. List the main runtime dependencies and what each appears to provide.
3. Find configuration entry points and document precedence.
4. Locate formatting, lint, type-check, test and build commands.
5. Inspect CI workflow files and compare them with local instructions.

## Independent exercise (20 min)
Create `commands-run.md` with exact setup/check commands, working directory, prerequisites and observed result. Mark commands you have not safely run.

## Exit check (10 min)
Why should you inspect CI rather than trust an old README command? What is the difference between a runtime dependency and a development dependency? How will you avoid exposing secrets in your notes?

## Evidence
Provide manifest paths, command output summaries and one discrepancy you found between docs and automation.

## References
- Python packaging: https://packaging.python.org/en/latest/
- GitHub Actions documentation: https://docs.github.com/en/actions
- The Twelve-Factor App — Config: https://12factor.net/config
