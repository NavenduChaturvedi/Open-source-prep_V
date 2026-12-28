# Day 7 — Developer environment challenge and revision

**Time:** 90 minutes  
**Outcome:** Use the command line to inspect the environment and create a reproducible project workspace.

## 1. Retrieval practice (10 min)

Without opening earlier lessons, write down:
- Four PowerShell navigation/file commands.
- Two ways to discover command syntax.
- The meaning of PATH.
- Two WinGet commands.
- Three Bash commands.
- The difference between a process and a program.

Check your answers against `revision.md`.

## 2. Practical challenge briefing (10 min)

You are preparing a clean workspace for a small open-source contribution. Create this structure:

```text
contributor-workspace/
  README.md
  environment/
    system-report.txt
    tool-inventory.txt
  project/
    src/
      hello.py
    tests/
    docs/
  archive/
```

You must use the terminal for all filesystem operations. You may use an editor to write file contents.

## 3. Build the workspace (25 min)

Suggested PowerShell commands:

```powershell
$root = Join-Path $HOME "contributor-workspace"
New-Item -ItemType Directory -Force -Path `
  "$root\environment", "$root\project\src", "$root\project	ests", `
  "$root\project\docs", "$rootrchive"
Set-Content "$root\README.md" "# Contributor Workspace"
Set-Content "$root\project\src\hello.py" 'print("Hello, open source!")'
```

Then:
1. Inspect the tree.
2. Verify the Python file exists.
3. Copy the README into `archive`.
4. Search for all `.py` and `.md` files under the workspace.
5. Save the listing to `environment/system-report.txt`.

## 4. Environment and tools report (15 min)

Record:
- Windows edition/build (use `Get-ComputerInfo` or `winver`).
- PowerShell version.
- Python version or “not found”.
- Git version or “not found”.
- Whether WSL is installed and its version.
- How each tool was checked.

Do not install missing tools just to make the report look complete.

## 5. Troubleshooting scenario (15 min)

A repository's README says:

```text
git clone <repository>
cd project
python -m pytest
```

But the learner sees:
- `git` is not recognised.
- `python` is not recognised.
- `py --version` works.

Write a safe troubleshooting sequence:
1. Discover whether Git exists (`Get-Command git`, `where.exe git`).
2. Inspect WinGet for Git, verify publisher and package ID.
3. Install only if missing and approved.
4. Check Python through `py`.
5. Explain why a new terminal may be needed after PATH changes.
6. Never download random executables from search results.

## 6. Self-assessment (10 min)

Rate each skill:
- 0 = cannot do it yet
- 1 = can do it with notes
- 2 = can do it independently

Skills: navigate; inspect files; create/copy/move; search text; inspect processes; read environment variables; explain PATH; inspect packages; use a pipeline; use Bash basics.

Any skill scored 0 should be practised again before Week 2.

**Completion evidence:** workspace tree, environment report, troubleshooting note and self-assessment.

## Week 1 exit standard

The learner is ready for Week 2 when she can:
- Navigate to an arbitrary directory and explain the path.
- Create and inspect a project skeleton from PowerShell.
- Find out why a command is not recognised without randomly changing PATH.
- Inspect a package before installing it.
- Compose a pipeline and save its output.
- Open Bash/WSL and perform basic file operations.

## Further study
Revisit the official references linked throughout Days 1–6. Do not add more tools or tutorials until the core operations feel routine.

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A development environment is not just a collection of installed applications. It is a repeatable arrangement of directories, tools, versions, environment settings and commands. A contributor should be able to answer: where is the project, which runtime is active, how do I run its tests, and where will generated output go?

A useful workspace separates concerns. `src` holds application code, `tests` holds checks, `docs` holds explanations, `data` holds practice inputs, and `reports` holds generated evidence. Real projects differ, so this is a learning layout rather than a universal law. The important skill is to read the project's existing conventions before imposing your own structure.

Troubleshooting should follow evidence. Record the exact command, current directory, tool version, full error text and the smallest reproduction. Change one thing at a time. If you change five settings at once and the problem disappears, you have not learned which change fixed it.

## Worked example: reason before running

Scenario: `git --version` works in one terminal but not another. Compare the shell type, `$env:PATH`, `Get-Command git` and whether the terminal was opened before or after installation. Scenario: a script cannot find `data/input.csv`. Print `Get-Location`, inspect the expected relative path and use `Resolve-Path` where possible. These are environment/path problems, not necessarily bugs in the script.

## Guided investigation

Create a contributor workspace with `src`, `tests`, `docs`, `data`, `reports` and `scripts`. Produce an environment report containing OS/shell, PowerShell version, Git version, Python version if installed, PATH discovery for Git/Python, and the current working directory. Include commands used, not just copied values.

## Common mistakes and how to recover

Do not install optional tools merely to make the checklist look complete. Do not upload environment reports publicly if they expose usernames, private paths, tokens or other sensitive information. Redact personal paths before sharing evidence.

## Why this matters in open-source engineering

This workspace becomes the staging ground for Weeks 2 and 3. Git will track selected project files; GitHub will host the remote collaboration workflow. Good environment habits reduce friction when the first real issue appears.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[PowerShell for Beginners — Nerd’s lesson](https://www.youtube.com/watch?v=UVUd9_k9C6A)** — Revisit only sections connected to concepts you could not explain during the challenge.
- **[Bash Scripting Tutorial — freeCodeCamp](https://www.youtube.com/watch?v=tK9Oc6AEnR4)** — Revisit commands, redirection and exit codes if needed.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
