# Week 1 — Revision Sheet

## Mental model
- **Terminal:** application that hosts text-based sessions.
- **Shell:** interprets commands (PowerShell, Bash).
- **Command:** shell built-in, cmdlet, function, alias or external executable.
- **Process:** running instance of a program.
- **CWD:** current working directory; base for relative paths.
- **PATH:** environment variable listing directories used to locate executables.

## PowerShell command reference

| Task | Command |
|---|---|
| Current directory | `Get-Location` |
| List entries | `Get-ChildItem` |
| Include hidden entries | `Get-ChildItem -Force` |
| Change directory | `Set-Location <path>` |
| Create directory | `New-Item -ItemType Directory <path>` |
| Create/write file | `Set-Content <path> <text>` |
| Append | `Add-Content <path> <text>` |
| Read file | `Get-Content <path>` |
| Copy | `Copy-Item <source> <destination>` |
| Move | `Move-Item <source> <destination>` |
| Rename | `Rename-Item <path> <new-name>` |
| Delete | `Remove-Item <path>` |
| Preview supported action | add `-WhatIf` |
| Search text | `Select-String -Path <path> -Pattern <text>` |
| Inspect process | `Get-Process` |
| Start program | `Start-Process <name>` |
| Inspect environment | `$env:NAME` |
| Split PATH entries | `$env:PATH -split ';'` |
| Discover command | `Get-Command <name>` |
| Help/examples | `Get-Help <name> -Examples` |

## Pipeline tools
- `Where-Object`: filter objects.
- `Sort-Object`: sort objects by property.
- `Select-Object`: select properties or limit results.
- `Measure-Object`: count/measure.
- `Tee-Object`: save output and pass it onward.
- `Out-File`: write output to a file.
- `>` replace/create redirected file; `>>` append.

## WinGet
```powershell
winget --version
winget search <query>
winget show --id <package-id>
winget install --id <package-id> --exact
winget list
winget upgrade
```
Verify package ID and publisher. Do not elevate by default.

## Bash quick reference
| Task | Bash |
|---|---|
| Current directory | `pwd` |
| List | `ls -la` |
| Home | `cd ~` |
| Create directories | `mkdir -p path` |
| Create empty file | `touch file` |
| Print file | `cat file` |
| Copy | `cp source destination` |
| Move/rename | `mv source destination` |
| Delete | `rm file` |
| Search files | `find . -name '*.md'` |

## Common troubleshooting sequence
1. Reproduce the exact error.
2. Check command discovery (`Get-Command`, `where.exe`).
3. Check whether an alternative launcher exists (e.g. `py`).
4. Inspect installation and PATH.
5. Verify the official publisher/source before installing.
6. Open a fresh terminal after environment changes.
7. Change one thing at a time and retest.

## Glossary
- **Absolute path:** complete path from a filesystem root.
- **Relative path:** path interpreted from CWD.
- **PID:** process identifier.
- **Environment variable:** named value inherited by processes.
- **Package manager:** tool for discovering/installing/updating software.
- **Pipeline:** mechanism that passes command output to another command.
- **WSL:** Windows Subsystem for Linux.
- **Bash:** common Unix/Linux shell.

## Week 1 mastery checklist
- [ ] Navigate directories using absolute and relative paths.
- [ ] Create a project structure without File Explorer.
- [ ] Read, copy, move, rename and search files.
- [ ] Inspect processes and environment variables.
- [ ] Explain PATH and diagnose command lookup.
- [ ] Search and inspect a WinGet package safely.
- [ ] Filter and sort objects with a pipeline.
- [ ] Save command output to files.
- [ ] Use basic Bash commands in WSL or a lab environment.
