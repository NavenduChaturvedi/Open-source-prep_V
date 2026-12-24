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
