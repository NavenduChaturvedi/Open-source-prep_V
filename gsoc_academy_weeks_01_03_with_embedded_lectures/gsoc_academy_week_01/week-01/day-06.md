# Day 6 — WSL and Bash introduction

**Time:** 90 minutes  
**Outcome:** Explain what WSL provides, identify the Bash prompt and use basic Linux commands.

## 1. Lecture (20 min)

The Windows Subsystem for Linux (WSL) allows a Linux distribution and Linux command-line tools to run on Windows. WSL 2 uses a lightweight virtualised Linux kernel environment. It is not the same as dual-booting and does not replace Windows.

Why developers use it:
- Many open-source projects document Linux-first workflows.
- Build and test tools may behave differently across operating systems.
- Linux shell skills are useful when reading contribution instructions and CI logs.

Windows paths and Linux paths differ:
- Windows: `C:\Users\Student\Projects`
- Linux: `/home/student/projects`

In WSL, Windows drives are commonly accessible under `/mnt`, e.g. `/mnt/c/Users/...`. For projects used heavily from Linux tools, storing files in the Linux filesystem is generally preferable for performance.

## 2. Check before installing (10 min)

In PowerShell:

```powershell
wsl --status
wsl --list --verbose
```

If WSL is not installed and the learner has permission, sufficient disk space and time for a restart, the official installation path is:

```powershell
wsl --install
```

This may require administrator privileges and a restart. Do not proceed on a managed/college device without permission. If WSL is already installed, do not reinstall it.

## 3. Bash basics (25 min)

Open the installed Linux distribution from the Start menu or run `wsl` in PowerShell.

Try:

```bash
pwd
whoami
ls
ls -la
cd ~
mkdir -p gsoc-cli-lab/day6
cd gsoc-cli-lab/day6
touch notes.txt
printf "Learning Bash
" > notes.txt
cat notes.txt
cp notes.txt copy.txt
mv copy.txt backup.txt
```

Key commands:
- `pwd`: print working directory.
- `ls`: list entries.
- `cd`: change directory.
- `mkdir -p`: create directories, including missing parents.
- `touch`: create an empty file or update its timestamp.
- `cat`: print file contents.
- `cp`: copy.
- `mv`: move or rename.
- `rm`: remove. Use carefully; deletion may not go to a recycle bin.

## 4. PowerShell ↔ Bash comparison (15 min)

| Task | PowerShell | Bash |
|---|---|---|
| Current directory | `Get-Location` | `pwd` |
| List files | `Get-ChildItem` | `ls` |
| Change directory | `Set-Location` | `cd` |
| Create directory | `New-Item -ItemType Directory` | `mkdir` |
| Read file | `Get-Content` | `cat` |
| Copy file | `Copy-Item` | `cp` |
| Move/rename | `Move-Item` | `mv` |
| Remove file | `Remove-Item` | `rm` |

Do not assume every command behaves identically just because names or aliases look similar.

## 5. Independent exercise (15 min)

In Bash:
1. Create `week1/bash-practice/{notes,scripts,data}`.
2. Create `notes/commands.txt` with five commands and descriptions.
3. Copy it to `data`.
4. Rename the copy to `commands-backup.txt`.
5. Print the current directory and list the tree.

If the `tree` utility is unavailable, use `find . -maxdepth 3 -print`.

## 6. Exit check (5 min)

1. What does WSL provide?
2. What is the Linux equivalent of `$HOME` in Bash?
3. What does `/mnt/c` usually represent?
4. Why should you be cautious with `rm`?

**Completion evidence:** terminal output showing the Bash practice directory and a short comparison of one PowerShell and one Bash command.

## Further study
- [Install WSL](https://learn.microsoft.com/en-us/windows/wsl/install)
- [Set up a WSL development environment](https://learn.microsoft.com/en-us/windows/wsl/setup/environment)
- [Basic WSL commands](https://learn.microsoft.com/en-us/windows/wsl/basic-commands)

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

Bash is a shell commonly used on Linux and macOS. WSL (Windows Subsystem for Linux) lets Windows run a Linux environment. A WSL distribution supplies a Linux user space; Bash is one shell you can use inside it. Installing WSL is optional for this week. The objective is to recognise the environment and understand basic commands, not to force a system change on a machine that lacks storage, permission or time.

The same idea can have different syntax. PowerShell uses `Get-ChildItem`; Bash commonly uses `ls`. PowerShell variables look like `$HOME`; Bash uses `$HOME` too, but assignment and expansion rules differ. PowerShell pipeline values are objects; Bash pipelines usually connect text streams. Commands such as `pwd`, `cd`, `mkdir`, `cp`, `mv`, `cat` and `grep` are common in Linux developer instructions.

Linux paths use `/` and have a single root `/`. Windows drives may be mounted in WSL under paths such as `/mnt/c`. Linux filesystems are generally case-sensitive, so `Readme.md` and `README.md` can be different names.

## Worked example: reason before running

In Bash, `pwd` prints the working directory, `ls -la` lists visible and hidden entries, `mkdir -p project/{src,tests,docs}` creates nested folders, and `find . -name '*.py'` searches recursively. In PowerShell, equivalent tasks use different cmdlets and quoting rules. Never paste a Bash command into PowerShell without checking which shell is active.

## Guided investigation

If WSL is already installed, open a Linux distribution and create `~/gsoc-bash-lab/{src,tests,docs}`. Create a README with `printf`, list it with `ls -la`, search with `find`, and inspect it with `cat`. If WSL is not installed or you lack permission, use an online shell or simply annotate the equivalent commands; do not spend the whole session troubleshooting installation.

## Common mistakes and how to recover

Be careful with case sensitivity, path separators, quoting and wildcard expansion. Avoid destructive commands such as `rm -rf` while learning. In Bash, quote paths containing spaces. In both shells, inspect the target before deleting it.

## Why this matters in open-source engineering

Many open-source projects use Linux-based CI runners and document commands for Bash. Being able to read a shell script or reproduce a CI command locally helps you investigate build failures.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Bash Scripting Tutorial for Beginners — freeCodeCamp](https://www.youtube.com/watch?v=tK9Oc6AEnR4)** — Focus on basic commands (03:24), scripts (06:21), redirection (16:23) and exit codes (41:31).
- **[Install WSL](https://learn.microsoft.com/en-us/windows/wsl/install)** — Installation is optional; read before enabling WSL.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
