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

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A useful mental model is a restaurant: the **terminal** is the counter where you place an order; the **shell** is the staff member interpreting your words; the **command** is the specific order; and the **program** is the kitchen doing the work. These are related, but they are not interchangeable. Windows Terminal is one terminal application. PowerShell is a shell that can run commands and scripts. `Get-ChildItem` is a PowerShell cmdlet; `python --version` usually launches an external executable. VS Code is an editor that can host a terminal panel—it does not magically turn every terminal into a VS Code command.

PowerShell cmdlets commonly use Verb-Noun names. `Get-Process` asks for process objects; `Stop-Process` requests termination. This naming convention is useful because you can discover families of commands instead of memorising a flat list. Run `Get-Command *Process*` and inspect the results. Then run `Get-Command Get-ChildItem | Format-List *` to see metadata about a command.

PowerShell's pipeline passes .NET objects. That is a major difference from the traditional Unix model, where pipelines commonly pass text streams. The object pipeline means the next command can inspect properties such as `Name`, `Length`, and `LastWriteTime` without parsing columns of printed text.

## Worked example: reason before running

Imagine you are in `C:\Users\Vaishnavi\Projects`. `Get-Location` tells you the current directory. `Get-ChildItem` lists its contents. `Get-Command python` tells you what PowerShell will execute for the name `python`; it does not prove the interpreter works. `python --version` actually attempts to launch it. These are three different diagnostic questions, so use the command that answers the question you have.

## Guided investigation

Run `Get-Help Get-ChildItem -Examples`, `Get-Command Get-ChildItem`, `Get-Alias dir`, and `Get-Member` on a command's output. Explain in your own words what each reveals. Then create `gsoc-cli-lab` and capture a transcript with `Start-Transcript` / `Stop-Transcript`.

## Common mistakes and how to recover

Do not confuse an alias with a separate program. `ls` and `dir` may resolve to PowerShell aliases; in another shell they may be different executables. Do not assume syntax transfers between PowerShell, Command Prompt and Bash. When a command fails, identify which layer failed: shell parsing, command lookup, permissions, or the program itself.

## Why this matters in open-source engineering

Open-source contributors routinely run setup, test, lint and build commands. Being able to discover commands and read help is more valuable than memorising a hundred commands. A contributor guide may say `make test`, `pytest`, or `npm run lint`; your job is to understand what shell you are using and what the command invokes.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[PowerShell for Beginners — Nerd’s lesson](https://www.youtube.com/watch?v=UVUd9_k9C6A)** — Use the opening shell-fundamentals section; practise Get-Command, Get-Help and Get-Alias.
- **[Microsoft PowerShell Beginners](https://learn.microsoft.com/en-us/shows/mvp-windows-and-devices-for-it/powershell-beginners)** — Authoritative companion for command discovery.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
