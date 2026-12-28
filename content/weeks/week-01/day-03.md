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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A **program** is the stored instructions; a **process** is one running instance of those instructions. Launching the same application twice can create two processes, each with its own PID, memory and handles. A process inherits environment variables from its parent when it starts. This explains why changing an environment variable in one terminal does not necessarily change an already-running application.

Environment variables are named values such as `TEMP`, `USERPROFILE` and `PATH`. PATH is a list of directories used by command lookup. When you type `python`, the command resolver searches according to shell and operating-system rules. If the executable is not discoverable, you may see “not recognized” even if Python exists somewhere on disk. Conversely, a command may resolve to an unexpected shim or app execution alias.

`Get-Command python` answers what PowerShell resolves. `where.exe python` searches PATH for matching executable files. `py --version` checks the Python launcher, if installed. These diagnostics are related but not identical. Do not “fix” PATH by replacing the entire variable: it can break Git, editors, language runtimes and system utilities.

## Worked example: reason before running

Suppose `python --version` fails but `py --version` succeeds. Python may be installed and reachable through the Windows Python launcher while the `python` command name is not configured as expected. Compare `Get-Command python -ErrorAction SilentlyContinue`, `where.exe python`, and `Get-Command py`. Report the evidence before changing anything.

## Guided investigation

Open Notepad, inspect it with `Get-Process notepad`, and record its PID. Display PATH one entry per line with `$env:PATH -split ';'`. Check `git`, `python` and `code` using `Get-Command`. For a simulated incident, write a diagnosis that separates installation, PATH, alias and terminal-refresh possibilities.

## Common mistakes and how to recover

Do not terminate a process merely because its name looks unfamiliar; inspect its path, owner and purpose first. Do not paste a random PATH string from the internet. PATH is machine/user configuration, and overwriting it can make other software unavailable. Open a new terminal after changing PATH because existing processes retain their inherited environment.

## Why this matters in open-source engineering

Build tools, test runners and language runtimes are often launched as child processes. When a contributor says “works on my machine”, environment differences—PATH, runtime version, environment variables—may be part of the explanation.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[PowerShell for Beginners — Nerd’s lesson](https://www.youtube.com/watch?v=UVUd9_k9C6A)** — Review the shell environment; the written lesson provides the PATH-specific walkthrough.
- **[Environment variables in PowerShell](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_environment_variables)** — Read about process, user and machine scopes.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
