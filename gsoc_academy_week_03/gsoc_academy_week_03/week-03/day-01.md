# Day 1 — Understand a GitHub repository

## Learning targets
Navigate a repository and explain its main surfaces: files, branches, commits, releases, issues, pull requests, and activity.

## Lecture (25 min)

### 1. GitHub is more than a code folder
A repository is the central project space. Besides source files and Git history, it may contain issues, pull requests, discussions, releases, project boards, security information, and community documentation.

A repository's default branch is the branch GitHub presents as the main line of development. It is often named `main`, but do not assume every project uses that name.

### 2. Repository anatomy
Inspect these areas:
- **Code:** current files and folders on the selected branch.
- **Branches:** parallel lines of development.
- **Commits:** history of changes.
- **Issues:** bug reports, feature requests, tasks, and discussion.
- **Pull requests:** proposed changes awaiting or undergoing review.
- **Actions:** automated workflows, such as tests and builds.
- **Releases:** published project versions and release notes.
- **Insights:** activity and contribution information.
- **Security:** security policy, advisories, and related features where enabled.

Not every repository enables every feature.

### 3. Profile basics
A useful profile can include a short bio, location at a broad level if desired, portfolio, and pinned projects. A profile is not a CV dump. Make sure pinned repositories have a useful README and do not expose private information.

### 4. Activity is context, not a quality score
A project with recent commits is not automatically healthy. Look at issue responses, release cadence, PR review activity, documentation freshness, and whether maintainers communicate. Some excellent projects are mature and change slowly.

## Demonstration (15 min)
Open https://github.com/octocat/Hello-World and inspect:
1. Repository description and default branch.
2. File list and README.
3. Recent commits.
4. Issues and pull requests.
5. Releases (if any).
6. Repository Insights.

Then open https://github.com/github/docs and compare its scale and community surfaces.

## Guided practice (20 min)
Choose one repository related to a language or tool she already knows (for example Python, SQLite, Flask, or a C library). Do not choose a project only because it is famous.

Record:
- Owner and repository name
- One-sentence purpose
- Main language(s)
- Default branch
- Last meaningful update you can identify
- Approximate number of open issues and PRs
- Whether it has releases
- One question the README answers
- One question the README does not answer

## Independent challenge (15 min)
Inspect a second repository in a different ecosystem. Write 5 differences in how it is organised or maintained.

## Exit check (10 min)
1. What is the difference between an issue and a pull request?
2. What does a default branch represent?
3. Why are stars and forks weak evidence of project health?

## Evidence (5 min)
Save `repository-tour.md` with both repository observations.

## Further reading
- GitHub Docs — About repositories: https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories
- GitHub Hello World: https://docs.github.com/en/get-started/using-github/hello-world
