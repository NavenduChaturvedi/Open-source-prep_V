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
