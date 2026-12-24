# Day 3 — Processes, environment variables and PATH

**Time:** 90 minutes  
**Outcome:** Inspect processes, read environment variables, explain PATH and diagnose a command-not-found error.

## 1. Lecture (25 min)

A **process** is a running instance of a program. A program is the executable or code; a process is that program while it is running, with its own process ID (PID), memory and resources.

PowerShell process commands:
- `Get-Process`: list processes.
- `Get-Process -Name notepad`: inspect a process by name.
- `Start-Process notepad`: launch a program.
- `Stop-Process`: terminate a process (use carefully).

An **environment variable** is a named value made available to processes. Examples:
- `USERPROFILE`: user profile directory.
- `TEMP`: temporary files directory.
- `PATH`: a list of directories searched when Windows resolves many executable commands.

When you type `python`, the shell/operating system must find a command with that name. PATH helps locate executables. If Python is installed but its directory is absent from PATH—or an app execution alias interferes—the command may not resolve as expected.

## 2. Demonstration (20 min)

```powershell
Get-Process | Select-Object -First 10
Get-Process -Name explorer
Start-Process notepad
Get-Process -Name notepad
```

Inspect environment variables:

```powershell
$env:USERPROFILE
$env:TEMP
$env:PATH
$env:PATH -split ';'
```

Find commands:

```powershell
Get-Command python -ErrorAction SilentlyContinue
where.exe python
python --version
```

These checks answer slightly different questions:
- `Get-Command` tells PowerShell what it resolves the command name to.
- `where.exe` searches locations on PATH for matching executable files.
- `python --version` tests whether the command actually launches.

## 3. PATH troubleshooting (15 min)

If `python` is not recognised:
1. Check whether Python is installed.
2. Try the Python launcher: `py --version`.
3. Inspect `Get-Command python` and `where.exe python`.
4. Check Windows Settings → Apps → Advanced app settings → App execution aliases if the result is unexpected.
5. If installation is needed, use the official Python installer or a trusted package manager.
6. Open a new terminal after changing PATH; existing processes inherit their environment when launched.

Do not blindly overwrite PATH. It is a list of entries, and replacing it can break other tools.

## 4. Guided exercise (15 min)

1. Open Notepad from PowerShell.
2. Find its process and record the PID.
3. Display `USERPROFILE`, `TEMP`, and each PATH entry on its own line.
4. Find the executable resolved by `Get-Command notepad`.
5. Check whether `git` and `python` are discoverable, without installing anything.

## 5. Independent challenge (10 min)

Write a short troubleshooting note for this scenario:

> A classmate installed Python yesterday. In a new PowerShell window, `python --version` says the command is not recognised, but `py --version` works.

Explain two likely causes and the next safe diagnostic step. Do not edit PATH yet.

## 6. Exit check (5 min)

1. What is a PID?
2. Why might a newly opened terminal see a PATH change while an old one does not?
3. Why should you avoid replacing the entire PATH value?
4. What is the difference between `Get-Command` and `where.exe`?

**Completion evidence:** a short environment report with OS, PowerShell version, Python/Git discovery results and PATH explanation.

## Further study
- [PowerShell environment variables](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_environment_variables)
- [Get-Process](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-process)
