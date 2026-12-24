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
