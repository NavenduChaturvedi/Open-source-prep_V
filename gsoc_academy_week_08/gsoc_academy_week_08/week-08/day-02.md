# Day 2 — Architecture and Directory Structure

**Target time:** 90 minutes

## Learning goals
- Infer architectural boundaries from source and configuration.
- Identify entry points, core modules, adapters and tests.
- Understand how data moves between major components.
- Create a useful architecture map without inventing one.

## Lecture (20 min)
### 1. Find the entry points
Look for:
- CLI entry points and `if __name__ == "__main__"`;
- web application factories and route registration;
- package `__init__` files and public exports;
- worker/task registration;
- test fixtures that construct the application.

Use targeted search rather than opening every file:
```powershell
Get-ChildItem -Recurse -File -Include *.py,pyproject.toml,setup.cfg
Select-String -Path (Get-ChildItem -Recurse -Filter *.py).FullName -Pattern "def main|create_app|Flask|FastAPI"
```
Adapt patterns to the repository's language and framework.

### 2. Classify directories by responsibility
Common categories include:
- public API/interface;
- domain or business logic;
- persistence/data access;
- external service adapters;
- configuration;
- tests and test data;
- docs/examples;
- build/release tooling.

These are hypotheses until confirmed by imports and execution flow.

### 3. Draw boundaries, not every file
A useful architecture map might show:
`CLI/API → application service → domain logic → repository/data adapter → database`
Add external services and test boundaries where relevant.

### 4. Read the dependency direction
Which modules import which? Does core logic depend on framework-specific code? Are there circular imports? Is a package's public interface intentionally narrower than its internal modules?

## Guided work (40 min)
1. Identify two or three entry points.
2. List the top-level directories and their likely roles.
3. Trace imports from one entry point into its first few modules.
4. Identify where external I/O occurs.
5. Draw a one-page architecture diagram with confidence labels: verified, likely, unknown.

## Independent exercise (20 min)
Create `architecture-map.md`. Include the diagram, important file paths, and one architectural question you cannot yet answer.

## Exit check (10 min)
What is the difference between a directory map and an architecture map? Why should architecture claims be backed by import or call relationships?

## Evidence
Save the diagram and source paths. Keep it small enough that another developer can understand it in two minutes.

## References
- Python import system: https://docs.python.org/3/reference/import.html
- Python packages: https://docs.python.org/3/tutorial/modules.html#packages
