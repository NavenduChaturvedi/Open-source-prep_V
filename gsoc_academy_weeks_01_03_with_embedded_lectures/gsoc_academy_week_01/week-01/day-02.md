# Day 2 — Files, folders and paths

**Time:** 90 minutes  
**Outcome:** Create, inspect, copy, move, rename, search and remove files using PowerShell.

## 1. Lecture (20 min)

A filesystem is a hierarchy. A path identifies an item in that hierarchy. A path may be absolute (`C:\Users\Student\...`) or relative (`.\notes\todo.md`).

PowerShell's common filesystem commands:
- `Get-ChildItem` (`ls`, `dir` aliases): list items.
- `New-Item`: create a file or directory.
- `Get-Content`: read a text file.
- `Set-Content`: replace file contents.
- `Add-Content`: append content.
- `Copy-Item`: copy.
- `Move-Item`: move.
- `Rename-Item`: rename.
- `Remove-Item`: delete.

**Safety habit:** inspect the target before deleting. Avoid running destructive commands with broad wildcards or administrator privileges.

## 2. Demonstration (20 min)

From `gsoc-cli-lab`:

```powershell
Set-Location "$HOME\gsoc-cli-lab"
New-Item -ItemType Directory -Path ".\day2"
Set-Content -Path ".\day2\todo.txt" -Value "Learn PowerShell`nPractise paths"
Get-Content ".\day2\todo.txt"
Add-Content ".\day2\todo.txt" -Value "Understand file operations"
Copy-Item ".\day2\todo.txt" ".\day2\todo-copy.txt"
Rename-Item ".\day2\todo-copy.txt" "backup.txt"
Get-ChildItem ".\day2" | Sort-Object Name
```

Search for a word in text files:

```powershell
Select-String -Path ".\day2\*.txt" -Pattern "PowerShell"
```

Inspect before removing, then remove only the known practice copy:

```powershell
Get-Item ".\day2\backup.txt"
Remove-Item ".\day2\backup.txt"
```

## 3. Important concepts (10 min)

- `-Path` accepts a path and may support wildcards.
- `-LiteralPath` treats wildcard characters as literal characters.
- `-Recurse` descends into subdirectories. Use it deliberately.
- `-WhatIf` previews many PowerShell changes without performing them.
- `-Confirm` asks before an action where supported.
- `Select-String` searches file content; `Where-Object` filters objects.

Example preview:

```powershell
Remove-Item ".\day2\old.txt" -WhatIf
```

## 4. Guided exercise (20 min)

Create this structure:

```text
gsoc-cli-lab/
  docs/
    setup/
      environment.txt
  src/
    main.py
  archive/
```

Put two lines in `environment.txt`. Put `print("Hello, contributor!")` in `main.py`.

Then:
1. Copy `environment.txt` into `archive`.
2. Rename the copy to `environment-backup.txt`.
3. Search `docs` for the word `PowerShell`.
4. Display only `.py` files beneath the lab.
5. Use `-WhatIf` to preview deleting the backup.

## 5. Independent challenge (15 min)

Create a folder named `project-skeleton` containing `src`, `tests`, `docs`, and `data`. Create `README.md` and `src/main.py`. Use commands only—no File Explorer.

Then write a command that lists all `.md` files under the lab recursively.

## 6. Exit check (5 min)

1. When would you use `Get-Content` rather than `Get-Item`?
2. What is the difference between `Copy-Item` and `Move-Item`?
3. Why is `-WhatIf` useful?
4. What does `-Recurse` change?

**Completion evidence:** the project-skeleton tree plus the recursive Markdown listing.

## Further study
- [PowerShell documentation](https://learn.microsoft.com/en-us/powershell/)
- Use `Get-Help <command> -Examples` for any command practised today.

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A filesystem is a tree. Directories are nodes that can contain files and other directories. A **path** identifies an item in that tree; it does not itself perform an action. `C:\Users\Vaishnavi\Projects\demo\README.md` is an absolute path because it starts at the drive root. `..\README.md` is relative because it is interpreted from the current working directory.

The current working directory (CWD) is process state. If your terminal is in `C:\\Projects\app`, then `src\main.py` means `C:\\Projects\app\src\main.py`. If you move to `C:\\Projects`, that same relative path refers somewhere else. This is why scripts sometimes work when launched from one folder but fail from another: they rely on an assumed CWD. Robust applications often derive paths from the script or configuration location instead of assuming where the user launched them.

PowerShell separates operations into cmdlets: `Get-Item` inspects an item, `Get-Content` reads its contents, `Copy-Item` duplicates it, and `Move-Item` changes its location. A file's metadata and its bytes are different things. A 2 KB text file has metadata such as name and modified time, while its content is the actual text.

## Worked example: reason before running

From the lab root, `Get-Content .\docs\setup\environment.txt` reads the file. `Get-Item` returns information about that file, not its text. `Copy-Item` creates another file; `Move-Item` relocates the original. `Set-Content` replaces existing contents, while `Add-Content` appends. This distinction matters: using `Set-Content` when you meant to append can silently erase earlier notes.

## Guided investigation

Create `project-skeleton\{src,tests,docs,data}` and add `README.md`, `src\main.py`, and `docs\setup.md`. From both the project root and its parent directory, list the Python files using paths that make sense from each location. Use `Resolve-Path` to prove what each relative path resolves to. Preview a deletion with `-WhatIf` before executing any destructive command.

## Common mistakes and how to recover

A common mistake is assuming `.` means the script's folder. In a shell, `.` means the current working directory. Another mistake is using broad wildcards with `Remove-Item`. First list the exact targets, then preview with `-WhatIf`, then remove only what you intended. `-Recurse` can affect an entire subtree; never add it casually.

## Why this matters in open-source engineering

Repositories depend on predictable layout: source code, tests, docs, configuration and data should have understandable locations. Contributors must be able to navigate unfamiliar trees quickly and distinguish generated files from source files.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[PowerShell for Beginners — Nerd’s lesson](https://www.youtube.com/watch?v=UVUd9_k9C6A)** — Use the filesystem demonstrations; reproduce each command in your own lab folder.
- **[PowerShell file-system management reference](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/)** — Look up Get-ChildItem, New-Item, Copy-Item, Move-Item and Get-Content.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
