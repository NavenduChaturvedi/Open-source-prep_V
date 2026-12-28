# Week 8, Day 1 — Repository reconnaissance: learn the shape before touching code

**Global day:** 50  
**Session target:** 90 minutes  
**Goal:** Build a disciplined first-pass map of an unfamiliar repository and judge whether its documentation, maintenance signals and contribution path are credible.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Why reconnaissance comes before coding

When you open an unfamiliar repository, the first temptation is to search for a function that looks interesting and start editing. Resist it. A repository is a working system with conventions, release constraints, supported Python versions, test infrastructure, documentation, maintainers and users. A technically correct patch can still be rejected if it violates project scope or duplicates work already underway.

Repository reconnaissance is a time-boxed investigation. The goal is not to understand every file. It is to answer a small set of questions: What does this project do? Who uses it? How is it installed? Where does its implementation live? How is correctness checked? How do contributors communicate with maintainers?

For this academy, use **HTTPX** (`encode/httpx`) as the primary case study. HTTPX is a Python HTTP client with synchronous and asynchronous APIs. It is a meaningful real-world project: it has public documentation, source modules, tests, scripts, a `pyproject.toml`, release history and a contribution guide. It is also complex enough that you must follow evidence rather than guess. Do not assume every part of HTTPX is beginner-sized; the purpose is to learn the investigation method.

Before beginning, inspect the current repository and record the date and commit SHA. The default branch changes. A reproducible investigation refers to a specific snapshot, not an invisible moving target.

## 2. A first-pass inspection sequence

Start with the project landing page and README. Extract the problem the project solves, supported Python versions, installation command, basic usage, documentation location and links to contribution instructions. Then inspect the root directory. Common signals include:

- `src/` or a package directory: production code.
- `tests/`: automated tests and fixtures.
- `docs/`: user and developer documentation.
- `pyproject.toml`: build metadata, dependencies, tool configuration and test settings.
- `requirements*.txt` or lock files: dependency inputs for particular workflows.
- `.github/`: issue templates, pull-request templates and automation.
- `scripts/`: repeatable development commands.

These are conventions, not laws. A repository may use another layout. Read what exists rather than forcing a familiar structure onto it.

Next, inspect recent commits and releases. Look for signs of active maintenance: recent releases, issue responses, pull-request reviews, CI activity, documented security reporting and clear ownership. A high star count is not proof of project health. Likewise, a quiet week does not prove abandonment. Treat each signal as evidence with limitations.

## 3. HTTPX reconnaissance exercise

Open the HTTPX README, contribution guide, `pyproject.toml`, source tree and tests directory. Note that the project contribution guide asks potential contributors to begin with discussion for many proposed changes and provides project-specific setup and test commands. That instruction takes precedence over generic advice to immediately open a pull request.

Record facts separately from interpretations. Example:

| Observation | Evidence | Interpretation |
|---|---|---|
| Tests live in `tests/` | Repository tree | Test layout is discoverable |
| Project uses `scripts/test` | Contribution guide | Use the project's wrapper, not an invented command |
| Python floor is in `pyproject.toml` | Project metadata | Local environment must satisfy declared support |

Do not claim a repository is “beginner friendly” just because it has a `good first issue` label. Read the issue, comments, related code and tests. A label is a hint, not a guarantee.

## 4. A repeatable reconnaissance workflow

1. Read the README and follow the official documentation link.
2. Find the license and contribution guide. Confirm the project accepts outside contributions and understand any required process.
3. Inspect root files and classify them as source, tests, docs, configuration, automation or generated assets.
4. Inspect recent release notes and a sample of recent merged pull requests.
5. Inspect CI workflows to see which checks run on proposed changes.
6. Record the current default branch and commit SHA.
7. Write three questions that remain unanswered. Good investigation records uncertainty instead of hiding it.

A simple local command set:

```bash
git clone https://github.com/encode/httpx.git
cd httpx
git rev-parse HEAD
git branch --show-current
git log -8 --oneline
ls
```

On Windows PowerShell, `Get-ChildItem` can replace `ls`. Git Bash works too. Avoid commands that modify files during reconnaissance.

## 5. Common mistakes

- **Reading every file immediately:** use a map and follow the path relevant to a question.
- **Judging by stars:** inspect maintenance, issue quality, releases and response patterns.
- **Ignoring contribution policy:** project-specific instructions outrank generic tutorials.
- **Treating an issue label as permission:** confirm the issue is still open, current and available.
- **Not recording the commit SHA:** later observations may become impossible to reproduce.

## Practical investigation

Create a repository dossier with: project purpose, license, supported Python versions, installation route, source/test/docs locations, test command, lint/check command, CI overview, contribution process, current commit SHA, and five evidence-backed maintenance observations. Add a confidence label (`high`, `medium`, `low`) to each interpretation.

**Acceptance criteria:** another learner can use your dossier to explain what HTTPX does, find its implementation and tests, install it using official instructions, and identify the correct contribution process without guessing.

**Debugging challenge:** find a root-level file that looks like dependency metadata. Explain what it controls and what it does not control. Compare it with the contribution guide's installation instructions.

**Checkpoint:** distinguish a repository fact, an interpretation and an assumption. Give one example of each from your dossier.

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
