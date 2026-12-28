# Day 2 — README, licenses and community health

## Learning targets
Read project documentation as a contributor; understand the role of license and community files; identify missing or unclear contributor information.

## Lecture (25 min)

### 1. README: the front door
A useful README usually answers:
- What is this project and who is it for?
- What problem does it solve?
- What features does it provide?
- How do I install or run it?
- How do I use it?
- How do I test it?
- Where can I get help or report a bug?
- How can I contribute?

A README can be technically correct and still be poor if a newcomer cannot get a minimal example running.

### 2. License: permission matters
A license defines permissions and conditions for using, modifying, and distributing a project. Do not assume that a public repository means the code is free to reuse. If no license is present, default copyright rules generally apply; do not treat missing license as permission.

Common broad families:
- **Permissive** (for example MIT, BSD, Apache-2.0): generally allow reuse with specified conditions.
- **Copyleft** (for example GPL family): impose conditions on distribution of derivative works.
- **Creative Commons:** commonly used for creative works and documentation, not generally recommended as a software-code license.

Do not provide legal advice or choose a license for someone else's project. Read the exact license text and project policy.

### 3. Contributor and community files
- `CONTRIBUTING.md`: setup, coding style, tests, branch/PR rules.
- `CODE_OF_CONDUCT.md`: expected behaviour and reporting process.
- `SECURITY.md`: how to report vulnerabilities privately.
- Issue and PR templates: what information maintainers need.
- `CITATION.cff`: how to cite the project, if relevant.

These files show how a project expects people to collaborate.

### 4. Repository health checklist
A project is easier to approach when it has:
- clear purpose and setup instructions;
- a license appropriate to its content;
- a contribution guide;
- tests and a documented way to run them;
- active or clearly maintained issue/PR discussions;
- a respectful community and security-reporting path.

No single checklist item guarantees quality. Use judgement.

## Demonstration (15 min)
Inspect the `github/docs` repository and locate its README, license, contributing guide, code of conduct, and security policy. Then inspect a smaller repository and note which files are absent.

## Guided practice (20 min)
Complete a health checklist for one repository:
| Item | Present? | Clear/useful? | Notes |
| README | | | |
| License | | | |
| CONTRIBUTING | | | |
| Code of conduct | | | |
| Security policy | | | |
| Tests / test instructions | | | |
| Issue templates | | | |
| PR template | | | |

## Independent challenge (15 min)
Find a repository with no obvious license or no contribution guide. Write what that absence means for a prospective contributor. Do not infer permission to reuse code.

## Exit check (10 min)
1. Does public visibility automatically grant permission to reuse code?
2. What does `CONTRIBUTING.md` usually explain?
3. Why should vulnerability reports not be posted publicly as ordinary issues?

## Evidence (5 min)
Save `project-health-checklist.md` and link the files you inspected.

## Further reading
- GitHub Docs — Repository best practices: https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories
- GitHub Docs — Licensing a repository: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository
- Choose a License: https://choosealicense.com/

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A README is the front door: it should explain what the project does, who it is for, how to install/use it and where to find more information. A good README is not necessarily exhaustive; it routes readers to the right documentation. Test setup instructions rather than assuming they work.

A license answers a legal question: what permissions and conditions apply to using, modifying and distributing the project? Copyright exists automatically in many jurisdictions. A public repository without an explicit license is not automatically “free to use” or open source in the OSI sense. Do not copy code from an unlicensed repository into your project without permission. Read the actual license text and any third-party notices.

`CONTRIBUTING` explains how to propose changes, run checks and communicate. `CODE_OF_CONDUCT` sets community behaviour expectations. `SECURITY` explains responsible vulnerability reporting. Issue and PR templates help contributors provide reproducible information. These files are project governance, not decorative paperwork.

## Worked example: reason before running

A README says “Run tests with `pytest`.” Follow the setup steps in a clean environment if practical. If the command fails because dependencies are missing, check whether the README documents installation first. Record the exact step and error. That evidence is much more useful than opening an issue saying “instructions don't work.”

## Guided investigation

Inspect five files in a candidate repository: README, LICENSE, CONTRIBUTING, CODE_OF_CONDUCT and SECURITY. For each, write the question it answers and one concrete instruction or rule it contains. If a file is absent, record “not found”; do not assume the project has no policy elsewhere.

## Common mistakes and how to recover

Do not interpret “MIT” or “Apache-2.0” from memory when a specific repository has additional notices. Do not copy source from an unlicensed repository. Do not report security vulnerabilities in public issues if the project provides a private disclosure channel.

## Why this matters in open-source engineering

A project with clear setup and contribution guidance reduces onboarding friction. Missing documentation can be a contribution opportunity, but first verify the gap and respect the project's preferred process.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Contributing to Open Source — James Pearce / freeCodeCamp](https://www.youtube.com/watch?v=mklEhT_RLos)** — Use the repository discussion around 00:14:10 as context; inspect real README, LICENSE and contribution files.
- **[Choose a License](https://choosealicense.com/)** — Compare common open-source licenses and their implications.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
