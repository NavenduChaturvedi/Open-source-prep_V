# Day 5 — Pipelines, filtering and redirection

**Time:** 90 minutes  
**Outcome:** Filter command output, sort it, select fields, and save results to files.

## 1. Lecture (25 min)

A pipeline sends the output of one command to another. In PowerShell, the pipeline passes .NET objects, not merely lines of text.

Example:

```powershell
Get-Process | Sort-Object CPU -Descending | Select-Object -First 5
```

Read it left to right:
1. Get process objects.
2. Sort them by CPU, descending.
3. Keep the first five.

Useful pipeline commands:
- `Where-Object`: keep objects matching a condition.
- `Sort-Object`: sort objects.
- `Select-Object`: choose properties or a limited number of objects.
- `Measure-Object`: calculate count, sum, average, etc.
- `Format-Table`: format output for display. Usually put formatting commands at the end.

**Redirection** sends output to a file:
- `>` creates/replaces a file with redirected output.
- `>>` appends output.
- `Tee-Object` writes output to a file while also passing it along.

PowerShell also distinguishes success output from error and warning streams. For now, focus on normal output and learn that errors may appear separately.

## 2. Demonstration (20 min)

```powershell
Get-ChildItem | Sort-Object Name
Get-ChildItem -File | Where-Object Extension -eq ".md"
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 5 Name, Id, WorkingSet64
Get-Process | Measure-Object
```

Save a directory listing:

```powershell
Get-ChildItem | Select-Object Name, Length, LastWriteTime | Out-File ".\inventory.txt"
Get-Content ".\inventory.txt"
```

Save and display a result:

```powershell
Get-Process | Select-Object -First 5 Name, Id | Tee-Object -FilePath ".\top-processes.txt"
```

## 3. Object pipeline vs text pipeline (10 min)

PowerShell pipeline objects retain properties and types. This is why `Sort-Object CPU` can sort a numeric property numerically.

In many Unix shells, pipelines commonly pass text streams. Bash tools such as `grep`, `sort`, `head` and `wc` operate on text. Neither approach is universally better; know which model your shell uses.

## 4. Guided exercise (20 min)

1. List all files under the lab, recursively.
2. Filter only `.txt` files.
3. Sort them by name.
4. Display only names and lengths.
5. Save that report to `file-report.txt`.
6. Count how many files were found.
7. Use `Tee-Object` to save a process listing while displaying it.

## 5. Independent challenge (10 min)

Produce `environment-summary.txt` containing:
- PowerShell version
- Current directory
- Number of files in the lab
- Names of the five largest files (if fewer than five, show all)

Use pipelines and redirection rather than manually typing the output.

## 6. Exit check (5 min)

1. What does the pipe character `|` do?
2. Why is PowerShell's pipeline more than text concatenation?
3. What is the difference between `>` and `>>`?
4. Why should formatting usually happen at the end of a pipeline?

**Completion evidence:** `file-report.txt` and `environment-summary.txt`.

## Further study
- [about_Pipelines](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pipelines)
- [about_Redirection](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_redirection)

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A pipeline connects commands so the output of one becomes the input of the next. In PowerShell, that output is normally a stream of objects. For example, `Get-Process | Sort-Object CPU -Descending | Select-Object -First 5` asks for processes, orders them by CPU, then selects five. Each stage has one responsibility. This is similar to composing small functions in a program.

`Where-Object` filters objects by a condition; `Sort-Object` orders them; `Select-Object` chooses properties or a subset; `Measure-Object` calculates counts or numeric summaries. PowerShell's formatting cmdlets such as `Format-Table` are primarily for display. Avoid formatting too early if later pipeline stages need the original objects.

Redirection writes output streams to files. `>` replaces a file; `>>` appends. PowerShell distinguishes success output and error output, among other streams. A command can produce useful output and still report errors, so a log should capture the information needed to diagnose the task.

## Worked example: reason before running

To create a report of the ten largest files in a practice directory, retrieve files recursively, sort by `Length` descending, select ten, and export or redirect the result. The important point is that `Length` is a property of file objects. You are not sorting text that happens to look like a table.

## Guided investigation

Build `process-report.txt` with the top five processes by CPU and `file-report.txt` with the largest ten files in your lab. First inspect the objects with `Get-Member`; then filter, sort and select. Repeat one report using `Out-File` and explain how display formatting differs from preserving structured data.

## Common mistakes and how to recover

Do not put `Format-Table` in the middle of a pipeline that expects objects. Do not assume `>` appends; it overwrites. If a report is empty, inspect each stage separately rather than treating the entire pipeline as one mysterious command.

## Why this matters in open-source engineering

Automation is often a pipeline: discover files, filter relevant ones, run checks, collect results and publish a report. Composable commands make investigation repeatable and reduce manual work.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[PowerShell for Beginners — Nerd’s lesson](https://www.youtube.com/watch?v=UVUd9_k9C6A)** — Watch the pipeline and objects sections, approximately 01:33:33–02:42:14. Predict outputs before running commands.
- **[about_Pipelines reference](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pipelines)** — Verify how objects move through a pipeline.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
