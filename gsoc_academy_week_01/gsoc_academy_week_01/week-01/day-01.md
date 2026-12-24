# Day 1 — Terminal, shell and PowerShell fundamentals

**Time:** 90 minutes  
**Outcome:** Explain terminal vs shell vs command, inspect the current location, navigate folders and ask commands for help.

## 1. Lecture (25 min)

A **terminal** is the interface that displays text input and output. Windows Terminal is an application that can host different shells.

A **shell** interprets what you type. PowerShell is both a command-line shell and a scripting language. Bash is another shell, commonly used on Linux.

A **command** is an instruction understood by the shell or a program. Examples:
- `Get-Location` — PowerShell cmdlet.
- `python --version` — launches an external executable.
- `cd` — a PowerShell alias for `Set-Location`.

An **IDE** is not a shell. VS Code can open a terminal panel, but the terminal still runs a shell such as PowerShell.

PowerShell commands often follow **Verb-Noun** naming: `Get-ChildItem`, `Set-Location`, `New-Item`. This makes unfamiliar commands easier to guess.

## 2. Guided demonstration (20 min)

Open Windows Terminal, choose PowerShell, and run each command separately:

```powershell
Get-Host
$PSVersionTable
Get-Location
Get-ChildItem
Get-ChildItem -Force
Get-Command Get-ChildItem
Get-Help Get-ChildItem
Get-Help Get-ChildItem -Examples
```

What to notice:
- `Get-Location` prints the current working directory.
- `Get-ChildItem` lists directory contents; `-Force` includes hidden/system items where accessible.
- `Get-Command` helps discover what a command name resolves to.
- `Get-Help` explains syntax and parameters. If local help is incomplete, use Microsoft Learn.

Move to the user's home directory:

```powershell
Set-Location $HOME
Get-Location
```

Create a safe practice area:

```powershell
New-Item -ItemType Directory -Path "$HOME\gsoc-cli-lab" -Force
Set-Location "$HOME\gsoc-cli-lab"
New-Item -ItemType Directory -Name notes, scripts, data
Get-ChildItem
```

## 3. Core notes (10 min)

- **Current working directory (CWD):** the directory relative paths are interpreted from.
- **Absolute path:** starts from a root, e.g. `C:\Users\Student\Documents`.
- **Relative path:** interpreted from the CWD, e.g. `.
otes` or `..\Downloads`.
- `$HOME`: PowerShell variable containing the current user's home directory.
- `.` means current directory; `..` means parent directory.
- PowerShell is object-oriented in its pipeline: commands can pass structured .NET objects, not just plain text.

## 4. Guided exercise (20 min)

Inside `gsoc-cli-lab`:
1. Print the current location.
2. List all visible and hidden entries.
3. Move into `notes`, then move back to the lab root using a relative path.
4. Display the full path of the current directory.
5. Use help to find the parameter that sorts directory entries by name.
6. List entries sorted by name.

**Hint:** `Get-ChildItem` supports `-Name`, `-Force`, and `Sort-Object`.

## 5. Independent challenge (10 min)

Without copying the demonstration:
- Create `week1`, `week2`, and `archive` directories under the lab.
- Move into `week2`.
- Return to the root using `..`.
- Find a command that displays only directory names.

Write down the command you used and why it works.

## 6. Exit check (5 min)

Answer without looking:
1. Is Windows Terminal the same thing as PowerShell?
2. What does the current working directory affect?
3. What is the difference between `.` and `..`?
4. Which command helps you inspect a command's syntax?

**Completion evidence:** a screenshot or copied terminal transcript showing the lab structure and the answers to the four exit questions.

## Further study
- [Getting started with PowerShell](https://learn.microsoft.com/en-us/powershell/scripting/learn/ps101/01-getting-started)
- [Running commands in the shell](https://learn.microsoft.com/en-us/powershell/scripting/learn/shell/running-commands)
