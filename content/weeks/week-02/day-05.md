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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

When two branches contain work that should come together, Git merges their histories. If one branch has commits not present in the other, Git finds a common ancestor (merge base) and compares the two sides. If edits do not overlap, Git can often combine them automatically. If both sides changed the same lines in incompatible ways, Git pauses with a conflict.

A conflict is not Git declaring one contributor wrong. It means the tool cannot infer the intended final text. Conflict markers show the competing versions: `<<<<<<<`, `=======`, and `>>>>>>>`. You must read the surrounding code and decide what the correct combined result should be. Sometimes the answer is one side; often it is a combination or a redesigned change.

After editing, remove all conflict markers, run relevant tests, stage the resolved file and complete the merge. `git status` tells you which paths remain unmerged. Never blindly choose “ours” or “theirs” without understanding the behaviour.

## Worked example: reason before running

Create a conflict intentionally: on branch A, change a sentence to “The tool prints JSON by default.” On branch B, change the same sentence to “The tool prints a table by default.” Merge one branch into the other. The conflict asks you to decide the actual product behaviour. If both formats should be supported, write a sentence that explains the option rather than choosing a side mechanically.

## Guided investigation

Reproduce the conflict in a disposable repository. Inspect `git status`, open the file, resolve it, search for `<<<<<<<` to ensure no markers remain, run the test or validation command, stage the file and finish the merge. Capture the final diff and explain your decision.

## Common mistakes and how to recover

Do not resolve a conflict by deleting markers and keeping random text. Do not commit while unresolved paths remain. Do not assume the conflict is limited to the visible line; inspect the full function or document section and test the result.

## Why this matters in open-source engineering

PRs frequently encounter conflicts when the base branch moves. A contributor who understands merge conflicts can update their branch without damaging the project's intended behaviour.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Git & GitHub Crash Course — freeCodeCamp](https://www.youtube.com/watch?v=mAFoROnOfHs)** — Watch 45:50–52:13 for merging and conflict resolution. Predict the resulting file before resolving.
- **[git-merge reference](https://git-scm.com/docs/git-merge)** — Read about fast-forward and three-way merges.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
