# Week 2 — Git: version control that you can trust

## The mission
By the end of this week, Vaishnavi should be able to use Git from PowerShell to create a repository, make meaningful commits, inspect history, work on branches, resolve a simple merge conflict, undo mistakes safely, and synchronise with a remote repository.

This is a command-line-first week. GitHub's website is not a substitute for understanding local Git.

## Assumed starting point
Week 1 covered PowerShell, paths, files, processes, and basic command-line workflows. We will use PowerShell throughout. Commands are written for a PowerShell prompt unless stated otherwise.

## Outcomes
- Explain the difference between Git and GitHub, and between a working tree, staging area, repository history, and remote.
- Configure Git identity and inspect configuration.
- Use `git status`, `git diff`, `git add`, and `git commit` deliberately.
- Read history with `git log` and inspect a commit.
- Create, switch, merge, and delete branches.
- Resolve a basic content conflict without blindly accepting one side.
- Choose between `restore`, `revert`, and `reset` for different recovery situations.
- Connect a local repository to a remote and use `clone`, `fetch`, `pull`, and `push`.

## 7-day map
| Day | Topic | Main evidence |
|---|---|---|
| 1 | Git mental model, install check, identity/config | `git --version`, config output, concept sketch |
| 2 | Repository, working tree, staging, commits | A repository with 3 intentional commits |
| 3 | Diff, history, `.gitignore`, commit quality | Useful history and ignore rules |
| 4 | Branches and parallel work | Feature branch with its own commits |
| 5 | Merge and conflict resolution | A deliberately resolved conflict |
| 6 | Undoing safely | Demonstration of restore/revert/reset distinctions |
| 7 | Remotes and collaboration workflow | A local repo pushed to a remote |

## Daily 90-minute structure
- 25 min: lecture and annotated notes
- 15 min: instructor demonstration / predict the command outcome
- 35 min: guided and independent terminal work
- 10 min: retrieval quiz
- 5 min: evidence and reflection

Take breaks if needed. The 90-minute target is a planning unit, not a timer to race.

## Important safety rules
1. Run `git status` before and after operations you do not fully understand.
2. Never paste a destructive Git command from a random forum into a real project.
3. Do not use `git reset --hard`, `git clean -fd`, or force-push as routine cleanup. They can discard work.
4. Practise recovery commands only inside the disposable lab repository created for this week.
5. A commit is not a backup. Keep important work backed up separately.

## Setup
Open PowerShell and check:
```powershell
git --version
```
If Git is missing, install Git for Windows from https://git-scm.com/download/win, then close and reopen PowerShell. Configure an identity:
```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global --list
```
Use an email you are comfortable associating with commits. For public GitHub contributions, GitHub also offers a private noreply address; that is covered in Week 3.

## Assessment
- Daily evidence: 7 small artefacts/screenshots or terminal transcripts.
- Practical challenge: build a clean local history, branch, merge a conflict, demonstrate recovery choices, and publish to a remote.
- Week quiz: 21 questions in `quiz-week-02.json`.
- Pass target: at least 16/21 quiz questions correct AND complete the practical challenge with no unexplained destructive command.

## Instructor notes
Vaishnavi already has DSA and DBMS experience, so do not spend time teaching generic data structures. Keep the emphasis on Git's model and the consequences of commands. Ask her to predict what changes before running each command. If a command surprises her, inspect `status`, `diff`, and `log` rather than guessing.

## Resources
- Git official site: https://git-scm.com/
- Pro Git (free online book): https://git-scm.com/book/en/v2
- GitHub Docs — About Git: https://docs.github.com/en/get-started/using-git/about-git
- GitHub Docs — Getting started with Git: https://docs.github.com/en/get-started/learning-to-code/getting-started-with-git
- GitHub's beginner video: https://www.youtube.com/watch?v=r8jQ9hVA2qs


## Video lectures and references
See [resources.md](resources.md) for curated lectures, timestamps, official documentation and a day-by-day viewing plan.
