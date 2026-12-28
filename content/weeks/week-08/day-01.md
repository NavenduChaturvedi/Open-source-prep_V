# Week 8, Day 1 — Repository reconnaissance: learn the shape before touching code

**Global day:** 50  
**Session target:** 90 minutes  
**Goal:** Build a disciplined first-pass map of an unfamiliar repository and judge whether its documentation, maintenance signals and contribution path are credible.

## Learning objectives

By the end of this session, you can:

- Explain why reconnaissance must happen before changing code or selecting an issue.
- Record a reproducible repository snapshot: URL, default branch, commit SHA, date and observed release context.
- Inspect the README, licence, contribution guide, project metadata, source/test layout and CI configuration using primary sources.
- Separate observations, interpretations and assumptions, and attach a confidence label to each interpretation.
- Identify the project's current contribution policy and list unanswered questions instead of guessing.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Read the concepts, inspect the primary-source checklist and work through the HTTPX example. |
| Exercise | 45 | Run the reconnaissance commands, record evidence and draft the first dossier sections. |
| Review | 15 | Complete the checkpoint, acceptance criteria and deliverables, then update your evidence log. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Repository snapshot:** the repository URL, default branch, commit SHA and date that bound what you inspected.
- **Primary source:** the repository's own code, documentation, issue tracker, workflow files or release notes. Prefer primary sources over blog posts and summaries.
- **Default branch:** the branch checked out by default and the usual base for contributions; for HTTPX at the curriculum check it was `master`.
- **Contribution guide:** project-specific instructions for reporting problems, discussing ideas, setting up the environment and submitting changes.
- **Health signal:** observable evidence of maintenance such as recent commits, releases, CI runs, issue responses or security guidance. A signal is evidence with limits, not proof.
- **Observation / interpretation / assumption:** an observation is directly verified; an interpretation explains evidence; an assumption is unverified and must be labelled.
- **Confidence label:** a short `high`, `medium` or `low` rating attached to an interpretation or assumption.

## 1. Why reconnaissance comes before coding

When you open an unfamiliar repository, the first temptation is to search for an interesting function and start editing. Resist it. A repository is a working system with conventions, release constraints, supported Python versions, test infrastructure, documentation, maintainers and users. A technically correct patch can still be rejected if it violates project scope or duplicates work already underway.

Repository reconnaissance is a time-boxed investigation. The goal is not to understand every file. It is to answer a small set of questions:

1. What does this project do, and who uses it?
2. How is it installed and tested?
3. Where do implementation, tests, documentation and automation live?
4. How do contributors communicate with maintainers, and what is the current contribution policy?
5. What evidence shows the project is maintained, and what does that evidence not prove?

For this academy, use **HTTPX** (`encode/httpx`) as the primary case study. HTTPX is a Python HTTP client with synchronous and asynchronous APIs. It has public documentation, source modules, tests, development scripts, a `pyproject.toml`, release history and a contribution guide. It is also complex enough that you must follow evidence rather than guess. Do not assume every part of HTTPX is beginner-sized; the purpose is to learn the investigation method on a real project.

The curriculum snapshot was checked on **2026-12-28** against the HTTPX default branch `master` at commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20` (latest release `0.29.0`, published 2026-11-26). Treat that as context, not as a permanent fact: record your own date and SHA when you start, because the default branch changes.

At the checked snapshot, two primary-source facts are especially important:

- The contribution guide (`docs/contributing.md`) says contributions should generally start with a discussion, and distinguishes a "Potential Issue" discussion from an "Ideas" discussion before maintainers decide whether something becomes an issue or a pull request.
- The pull-request template (`.github/PULL_REQUEST_TEMPLATE.md`) states that HTTPX is in **low-level maintenance** and feature work is focused on `encode/hip`. Also check the issue tracker and current maintainer comments; do not assume a feature request is welcome just because the repository is active.

That is why a generic "find a good first issue and open a PR" workflow is unsafe here. Read the project's current policy first.

## 2. A first-pass inspection sequence

Start with the project landing page and README. Extract the problem the project solves, supported Python versions, installation command, basic usage, documentation location and links to contribution instructions. Then inspect the root directory. Common signals include:

| Path | What it often tells you |
| --- | --- |
| `httpx/` or `src/` | Production package code and public exports. |
| `tests/` | Test layout, fixtures, test doubles and coverage conventions. |
| `docs/` | User and contributor documentation, including `docs/contributing.md`. |
| `pyproject.toml` | Build metadata, Python version floor, dependencies, tool configuration and pytest settings. |
| `requirements*.txt` or lock files | Development dependency inputs for a particular workflow. |
| `.github/` | Issue templates, pull-request templates and CI automation. |
| `scripts/` | Repeatable development commands such as install, test, lint, check and docs. |
| `CHANGELOG.md` and releases | Change history and maintenance cadence. |

These are conventions, not laws. A repository may use another layout. Read what exists rather than forcing a familiar structure onto it.

Next, inspect recent commits and releases. Look for signs of active maintenance: recent releases, issue responses, pull-request reviews, CI activity, documented security reporting and clear ownership. A high star count is not proof of project health. Likewise, a quiet week does not prove abandonment. Treat each signal as evidence with limitations.

## 3. HTTPX reconnaissance exercise

Open the HTTPX README, contribution guide, `pyproject.toml`, source tree, tests directory and `.github/workflows/`. Note that the project contribution guide provides project-specific setup and test commands (`scripts/install`, `scripts/test`, `scripts/lint`, `scripts/check`). That instruction takes precedence over generic advice from tutorials.

Record facts separately from interpretations. Use a three-column log:

| Observation | Evidence | Interpretation (confidence) |
| --- | --- | --- |
| Tests live in `tests/` with subfolders such as `tests/client` and `tests/models`. | Repository tree at the inspected SHA. | Test layout mirrors package areas, making behaviour-specific tests discoverable. (High) |
| The development guide uses `scripts/test` and warns that tests use ports 8000 and 8001. | `docs/contributing.md`. | Local test runs can fail from port conflicts unrelated to a code defect. (High) |
| `pyproject.toml` declares `requires-python = ">=3.10"`. | `pyproject.toml` at the inspected SHA. | Use a Python interpreter that satisfies the declared support range. (High) |
| The PR template says feature work is focused on `encode/hip`. | `.github/PULL_REQUEST_TEMPLATE.md`. | Confirm current scope and maintainer direction before proposing a new feature. (High; policy may change.) |

Do not claim a repository is "beginner friendly" just because it has a `good first issue` label. Read the issue, comments, related code and tests. A label is a hint, not a guarantee, and current policy may have changed since the label was applied.

A simple local command set is:

```bash
git clone https://github.com/encode/httpx.git
cd httpx
git rev-parse HEAD
git branch --show-current
git log -8 --oneline
ls
```

On Windows PowerShell, use equivalent commands:

```powershell
git clone https://github.com/encode/httpx.git
Set-Location httpx
git rev-parse HEAD
git branch --show-current
git log -8 --oneline
Get-ChildItem -Force
```

Avoid commands that modify tracked files during reconnaissance. `git clone` creates a new directory; after that, read-only commands such as `git log`, `Get-Content` and `git status` are safe.

## 4. A repeatable reconnaissance workflow

1. Read the README and follow the official documentation link.
2. Find the licence and contribution guide. Confirm what process the project requires for bugs, features and pull requests.
3. Inspect root files and classify them as source, tests, docs, configuration, automation or generated assets.
4. Inspect recent commits, releases and a sample of recent merged pull requests.
5. Inspect CI workflows to see which checks run on proposed changes.
6. Record the current default branch and commit SHA.
7. Write three questions that remain unanswered. Good investigation records uncertainty instead of hiding it.

## 5. Common mistakes and debugging

- **Reading every file immediately:** use a map and follow the path relevant to a question. Broad reading creates the illusion of progress without evidence.
- **Judging by stars:** inspect maintenance, issue quality, releases and response patterns. Popularity does not prove contributor support.
- **Ignoring contribution policy:** project-specific instructions outrank generic tutorials. For HTTPX, check the discussion-first guidance and the low-level maintenance note.
- **Treating an issue label as permission:** confirm the issue is still open, current and available, and follow the project's required process.
- **Not recording the commit SHA:** later observations become impossible to reproduce when `master` moves.
- **Mixing facts with guesses:** label assumptions (`low` confidence) instead of presenting them as verified architecture.

**Debugging challenge:** find a root-level file that looks like dependency metadata (for example `pyproject.toml` or `requirements.txt`). Explain what each file controls and what it does not control. Compare it with `docs/contributing.md` and `scripts/install`: which file declares the package and Python version floor, and which file drives the development installation workflow? Write down any mismatch between what you expected and what the files actually say.

## 6. Practical task

Create the investigation folder for the week and produce the reconnaissance evidence. Work in your local clone, not against the upstream repository.

### Step 1 — Create the dossier workspace

```text
investigation/
  report.md
  architecture-map.md
  execution-trace.md
  commands-run.md
  test-map.md
  bug-investigation.md
  contribution-hypothesis.md
  evidence/
```

Create all seven Markdown files now; later days add to them. Put raw command output, screenshots or saved scripts in `investigation/evidence/`. Do not paste secrets or personal data into any file.

### Step 2 — Record the snapshot

At the top of `investigation/report.md`, add:

```text
Inspected repository: https://github.com/encode/httpx
Inspected date (UTC):
Default branch:
Commit SHA:
Latest release observed:
Local Python version:
```

Fill every field from commands you actually ran. Add the same snapshot fields to the header of `investigation/commands-run.md`.

### Step 3 — Collect first-pass evidence

Run the reconnaissance commands and inspect at least:

- `README.md`;
- `docs/contributing.md`;
- `.github/PULL_REQUEST_TEMPLATE.md`;
- `pyproject.toml`;
- the `httpx/`, `tests/`, `scripts/` and `.github/workflows/` directories;
- recent commits and releases.

Record the exact command and a short result in `investigation/commands-run.md`. For example:

| Purpose | Command | Observed result | Taken at |
| --- | --- | --- | --- |
| Commit snapshot | `git rev-parse HEAD` | Paste the SHA. | UTC timestamp |
| Branch | `git branch --show-current` | Paste the branch name. | UTC timestamp |
| Recent history | `git log -8 --oneline` | Summarise the last eight commits. | UTC timestamp |

### Step 4 — Write the reconnaissance memo

In `investigation/report.md`, write:

1. A project profile: purpose, users, licence, main language, supported Python range, official docs and repository URL.
2. Five evidence-backed maintenance observations. For each, include the source path or command and a confidence label.
3. The current contribution process as stated by primary sources, including any requirement to discuss before opening an issue or PR.
4. Three open questions you cannot answer from the current evidence.

### Step 5 — Complete the checkpoint

Answer the checkpoint below in your own words, then check every item in the acceptance criteria.

**Checkpoint:** distinguish a repository fact, an interpretation and an assumption. Give one concrete example of each from your dossier, and explain what evidence would raise the confidence of the assumption.

## Acceptance criteria

- [ ] `investigation/report.md` records the repository URL, current default branch, commit SHA, observation date and local Python version.
- [ ] The project profile identifies the purpose, licence, supported Python range, implementation location, test location and official documentation.
- [ ] At least five maintenance/contribution observations cite a primary source (file path, command output or URL).
- [ ] Each interpretation has a confidence label and no assumption is presented as a verified fact.
- [ ] The current contribution policy is summarised accurately, including the discussion-first guidance and any scope/maintenance statement you found.
- [ ] At least three genuine open questions are recorded without invented answers.
- [ ] `investigation/commands-run.md` contains exact commands, outputs or summaries, and UTC timestamps.
- [ ] No files outside the clone or investigation folder were modified; `git status --short` is clean in the clone.

## Deliverables

Submit or keep in your workspace:

- `investigation/report.md` — project profile, maintenance/contribution evidence and open questions.
- `investigation/commands-run.md` — snapshot and reconnaissance commands with results.
- `investigation/evidence/` — optional raw logs or screenshots referenced by the report.
- A one-paragraph checkpoint answer distinguishing fact, interpretation and assumption.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study repository.
- [HTTPX README](https://github.com/encode/httpx/blob/master/README.md) — project purpose, installation and official documentation links.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — project-specific policy, setup and testing workflow.
- [HTTPX pull-request template](https://github.com/encode/httpx/blob/master/.github/PULL_REQUEST_TEMPLATE.md) — current contribution scope and checklist signals.
- [HTTPX project metadata](https://github.com/encode/httpx/blob/master/pyproject.toml) — declared Python support, dependencies and tool configuration.
- [HTTPX documentation](https://www.python-httpx.org/) — official user-facing documentation.
- [HTTPX issues](https://github.com/encode/httpx/issues) and [discussions](https://github.com/encode/httpx/discussions) — check current status and maintainer guidance; do not assume a live issue is available.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — platform workflow and issue/PR basics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — community practices and communication.
- [Git documentation](https://git-scm.com/docs) — reference for inspection commands.
- [Git & GitHub Crash Course for Beginners](https://www.youtube.com/watch?v=mAFoROnOfHs) — optional video refresher for clone, commit, branch and remote terminology.
- [Complete Guide to Open Source - How to Contribute](https://www.youtube.com/watch?v=yzeVMecydCE) — optional video overview of contribution etiquette and workflow.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- The reconnaissance sections of `investigation/report.md`.
- The command log in `investigation/commands-run.md`.
- Optional raw evidence under `investigation/evidence/`.
- Your checkpoint answer separating fact, interpretation and assumption.

## Reflection

1. What did you verify rather than assume?
2. What would a maintainer or another learner need to reproduce your snapshot?
3. What remains uncertain, and what is the next smallest investigation?
