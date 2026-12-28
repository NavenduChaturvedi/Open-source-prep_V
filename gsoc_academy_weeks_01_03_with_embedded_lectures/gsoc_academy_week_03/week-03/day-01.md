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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A GitHub repository is more than a folder of source files. It is a project workspace containing code, history, branches, releases, issues, pull requests, discussions, automation and governance information. The Code tab helps you inspect files and branches; Issues captures bugs and proposals; Pull requests shows proposed changes; Actions often shows automated checks; Releases and tags identify published versions.

A repository's default branch is the branch GitHub presents by default, often `main`. A commit is a recorded snapshot; a release is a project-defined distribution milestone, sometimes with downloadable artifacts and release notes. Stars are a discovery/interest signal, not proof of code quality, security or mentorship. Recent activity is useful context, but a quiet repository may be stable or maintained on a different cadence.

A contributor should learn to navigate before editing. Inspect the root files, directory structure, recent commits, open issues, merged PRs and project documentation. This first reconnaissance prevents avoidable questions and helps you understand the project's conventions.

## Worked example: reason before running

Choose a small active repository. Locate its default branch, latest release, latest commit, issue tracker, pull-request list and Actions tab. Find one recently merged PR and compare its title, description, changed files and review discussion. Write down what you can verify and what remains uncertain.

## Guided investigation

Create a repository inspection report with project purpose, language/stack, default branch, release cadence evidence, recent maintainer activity, issue/PR links, and likely entry points. Do not infer health from stars alone. Cite exact pages or commit dates in your report.

## Common mistakes and how to recover

Do not treat public visibility as permission to reuse code without checking the license. Do not assume every issue is open for work. Do not judge maintainers from one unanswered issue; look for patterns and project policy.

## Why this matters in open-source engineering

GSoC applicants need to evaluate organisations and projects as engineering communities, not just lists of attractive ideas. Repository literacy is the first step in deciding whether a project is a sensible learning environment.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Contributing to Open Source — James Pearce / freeCodeCamp](https://www.youtube.com/watch?v=mklEhT_RLos)** — Start around 00:14:10 for repositories, issues and pull requests.
- **[GitHub Skills — Introduction to GitHub](https://github.com/skills/introduction-to-github)** — Complete the guided repository workflow.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
