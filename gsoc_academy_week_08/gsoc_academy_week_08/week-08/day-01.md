# Day 1 — Repository Reconnaissance: Know What You Are Looking At

**Target time:** 90 minutes

## Learning goals
- Establish what a project does and who it serves.
- Inspect repository health and contribution guidance.
- Identify the most useful first files without reading everything.
- Separate facts from assumptions.

## Lecture (20 min)
### 1. Start with the repository, not the code
Before opening source files, inspect:
- README and project description;
- licence;
- contribution guide and code of conduct;
- release notes/changelog;
- issue and pull-request activity;
- supported versions and installation instructions;
- CI status and test instructions.

These reveal the project's purpose, expected workflow and maintenance signals. A repository with many stars is not necessarily a healthy or welcoming project.

### 2. Build a first-pass map
Useful commands:
```powershell
git status
git log -5 --oneline
git branch -a
git remote -v
Get-ChildItem -Force
Get-ChildItem -Recurse -File | Select-Object -First 80
```
On a large repository, limit output. Exclude generated directories such as `.git`, virtual environments, build output and dependency caches.

### 3. Ask useful questions
- What problem does this project solve?
- Who uses it: end users, developers, another service?
- What are its public interfaces?
- Which language and framework dominate?
- How do contributors run tests?
- What does the project explicitly not support?

### 4. Avoid premature conclusions
A folder named `utils` does not tell you what the architecture is. A README may be stale. Confirm important claims against current source, configuration and tests.

## Guided work (40 min)
Choose your target repository and record:
1. Project purpose in two sentences, citing evidence.
2. Main language, framework and supported runtime versions.
3. Licence and contribution guide location.
4. Last few meaningful commits and whether the project appears maintained.
5. Setup and test commands from official project documentation.
6. Three uncertainties you need to investigate.

## Independent exercise (20 min)
Write the first page of `investigation/report.md` with project overview, evidence and open questions. Do not yet propose code changes.

## Exit check (10 min)
Why are stars a weak proxy for project health? Which repository files tell you how to contribute? What is one claim you initially assumed but then verified?

## Evidence
Commit or save the reconnaissance notes with file paths and links.

## References
- GitHub repository documentation: https://docs.github.com/en/repositories
- GitHub community health files: https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions
