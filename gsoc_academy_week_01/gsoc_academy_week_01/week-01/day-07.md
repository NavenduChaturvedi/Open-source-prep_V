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
