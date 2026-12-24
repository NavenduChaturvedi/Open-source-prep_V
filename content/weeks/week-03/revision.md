# Week 3 revision — GitHub collaboration

## Key concepts
- **Repository:** project files and revision history hosted on GitHub.
- **Issue:** discussion/tracking for bugs, tasks, feature requests, questions.
- **Pull request:** proposal to merge changes from a head branch into a base branch.
- **Fork:** server-side copy under another account/organisation.
- **Clone:** local copy of a repository and its history.
- **Origin:** common name for your fork or primary remote.
- **Upstream:** common name for the original repository.
- **Maintainer:** person/team responsible for project direction and review.
- **CI:** automated checks such as tests, linting, and builds.

## Repository inspection checklist
1. What problem does this project solve?
2. Who uses it?
3. What is the default branch?
4. Is the README enough to install and run a minimal example?
5. Is there a license?
6. Is there a contribution guide?
7. Are community and security policies present?
8. How are tests run?
9. Are issues and PRs receiving meaningful responses?
10. What is the smallest useful contribution?

## Fork workflow
```powershell
git clone https://github.com/YOUR-USERNAME/REPO.git
Set-Location REPO
git remote add upstream https://github.com/ORIGINAL-OWNER/REPO.git
git remote -v
git fetch upstream
git switch main
git merge upstream/main
git push origin main
git switch -c docs/my-change
# edit and verify
git add <files>
git diff --staged
git commit -m "Clarify installation instructions"
git push -u origin docs/my-change
```
Use the actual default branch name and project-specific workflow.

## Pull request checklist
- Correct base repository and branch?
- Correct head fork and branch?
- Clear title and summary?
- Motivation and issue link?
- Focused diff?
- Tests / verification explained?
- Risks and limitations stated?
- Project contribution rules followed?
- No secrets or unrelated changes?

## Good issue triage
Check that it is open, relevant, reproducible/understandable, not already being handled, within project policy, and reasonably scoped. Labels are hints, not guarantees.

## Community etiquette
- Search before asking.
- Provide context and reproduction steps.
- Ask one focused question.
- Respect maintainer time.
- Do not spam, demand assignment, or repeatedly ping.
- Accept review as collaboration, not personal criticism.
- Understand and verify AI-assisted work; obey the project's policy.

## Glossary
- **Base:** target repository/branch for a PR.
- **Head:** source repository/branch containing proposed changes.
- **Fork-and-pull:** contribute from your fork through a PR.
- **Review:** feedback and approval/request-changes process.
- **Maintainer:** project steward who triages and reviews contributions.
- **Good first issue:** label indicating an issue is intended to be newcomer-friendly; not a guarantee.
- **Upstream sync:** bringing changes from the original repository into your fork.
