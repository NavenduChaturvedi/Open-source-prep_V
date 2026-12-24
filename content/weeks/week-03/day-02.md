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
