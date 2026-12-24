# Day 5 — Merge branches and resolve conflicts

## Learning targets
Merge a feature branch into `main`; understand fast-forward and three-way merges at a high level; resolve a simple content conflict.

## Lecture (25 min)

### 1. What merge does
Merging combines histories. If `main` has not moved since the feature branch was created, Git may fast-forward the branch pointer. If both branches have new commits, Git usually creates a merge commit with both histories as parents.

### 2. A conflict is a request for a human decision
A conflict happens when Git cannot safely determine how to combine changes. The file may contain markers:
```text
<<<<<<< HEAD
content from the current branch
=======
content from the branch being merged
>>>>>>> feature/name
```
These markers are not valid final content. Edit the file into the intended result, remove all markers, inspect it, then stage and complete the merge.

### 3. The safe conflict workflow
```powershell
git status
# open the conflicted file and edit it
git diff
git add <resolved-file>
git status
git commit
```
If you want to abandon the merge before completing it:
```powershell
git merge --abort
```
Only do this when a merge is in progress and you intend to return to the pre-merge state.

## Demonstration (15 min)
First merge the branch created on Day 4:
```powershell
git switch main
git merge docs/add-glossary
git log --oneline --decorate --graph --all
```
Then create a safe conflict in the lab:
1. On `main`, edit the same line in `conflict-demo.txt` and commit.
2. Create a branch from the previous commit before that main edit (the instructor should demonstrate the exact starting point using `git log`).
3. Edit that same line differently on the branch and commit.
4. Merge the branch into `main` and inspect the conflict markers.

For a deterministic practice, use the supplied guided sequence below instead of guessing commit IDs.

## Guided conflict lab (20 min)
Create a new disposable repository:
```powershell
New-Item -ItemType Directory -Force "$HOME\git-conflict-lab"
Set-Location "$HOME\git-conflict-lab"
git init
"colour=blue" | Set-Content setting.txt
git add setting.txt
git commit -m "Add initial setting"
git switch -c change/green
"colour=green" | Set-Content setting.txt
git commit -am "Set colour to green"
git switch main
"colour=red" | Set-Content setting.txt
git commit -am "Set colour to red"
git merge change/green
```
The merge should stop with a conflict. Inspect `setting.txt` and `git status`. Resolve the file to the intentional final value `colour=purple` (this is a human decision, not a Git feature):
```powershell
"colour=purple" | Set-Content setting.txt
git add setting.txt
git commit -m "Merge green change and resolve setting conflict"
git status
git log --oneline --graph --all
```

## Independent challenge (15 min)
In the original lab, merge one of the feature branches into `main`. If it has already been merged, create a new small branch, make one documentation change, and merge it. Write down whether Git fast-forwarded or created a merge commit, and why.

## Exit check (10 min)
1. What do conflict markers indicate?
2. Why must you remove the markers before completing a merge?
3. What does `git merge --abort` do?

## Evidence (5 min)
Submit the resolved `setting.txt`, the merge commit from `git log`, and a short explanation of your resolution choice.

## Further reading
- Pro Git, 3.2 Basic Branching and Merging: https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging
- GitHub Docs — About merge conflicts: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/addressing-merge-conflicts/about-merge-conflicts
