# Day 4 — Installing tools and package managers

**Time:** 90 minutes  
**Outcome:** Explain package managers and use WinGet to search, inspect, install and list software safely.

## 1. Lecture (20 min)

A **package manager** automates software discovery, installation, upgrades and removal. It can reduce manual setup and make a development environment more repeatable.

Windows includes WinGet through the App Installer component on supported Windows 11 systems. WinGet is a client for the Windows Package Manager service.

Useful commands:
- `winget --version`
- `winget search <query>`
- `winget show <package>`
- `winget install <package>`
- `winget list`
- `winget upgrade`
- `winget --help`

**Important:** search results can contain similarly named packages. Verify the package ID, publisher and source before installing. Do not run a terminal as Administrator by default. Elevation should be exceptional, not a reflex.

## 2. Demonstration (20 min)

First inspect WinGet:

```powershell
winget --version
winget --help
winget search vscode
```

Inspect a result using its exact package ID from your search output:

```powershell
winget show --id Microsoft.VisualStudioCode
```

If the package identity and publisher are correct and installation is wanted, install:

```powershell
winget install --id Microsoft.VisualStudioCode --exact
```

Then inspect installed packages:

```powershell
winget list
winget list --name "Visual Studio Code"
```

Do not install VS Code if it is already installed. The purpose is to understand the workflow, not accumulate duplicate applications.

## 3. Package-management concepts (15 min)

- **Package:** a distributable software unit plus metadata and installation instructions.
- **Repository/source:** a catalogue from which package metadata and installers are obtained.
- **Package ID:** a stable identifier used to disambiguate a package.
- **Version:** a specific release of software.
- **Upgrade:** replace an installed version with a newer one.
- **Publisher:** the entity responsible for the software. Verify it before installation.

A package manager does not make every package trustworthy. You remain responsible for checking what you install.

## 4. Guided exercise (20 min)

Without installing anything:
1. Search for Git.
2. Inspect its exact package ID and publisher.
3. Search for Python.
4. Inspect the result and note the available version.
5. Run `winget list` and find whether either is already installed.
6. Write down the exact command you would use to install Git, but do not run it unless Git is actually missing and installation is approved.

## 5. Independent challenge (10 min)

Create a small `tool-inventory.md` in the lab containing:
- Tool name
- Installed? (yes/no)
- Version (if available)
- How you verified it
- Official publisher/project

Include Python, Git, VS Code and Windows Terminal.

## 6. Exit check (5 min)

1. Why search before installing?
2. Why prefer an exact package ID?
3. Does using WinGet guarantee that a package is safe?
4. Why should you avoid running every terminal as Administrator?

**Completion evidence:** tool inventory and one example of a package inspected but not installed.

## Further study
- [Use WinGet to install and manage applications](https://learn.microsoft.com/en-us/windows/package-manager/winget/)
- [WinGet search command](https://learn.microsoft.com/en-us/windows/package-manager/winget/search)

---

# Deeper lesson — understand the model, not just the commands

## The concept in depth

A package manager is a tool that discovers, installs, upgrades and sometimes removes software from configured sources. On Windows, WinGet is the Windows Package Manager client. It does not mean every package is automatically safe or compatible. A package has an identity, publisher, version, source and installer behaviour. Treat installation as a trust decision.

Distinguish three layers: the package manager (`winget`), the package identifier (for example, a publisher-qualified ID), and the installed application (the actual files and commands). Searching by display name can return multiple similarly named packages. Verify publisher and package ID before installing. `winget search`, `winget show`, `winget list` and `winget upgrade` answer different questions: discover candidates, inspect a candidate, inspect installed software, and identify available upgrades.

## Worked example: reason before running

For a tool such as Git, first run `winget search Git.Git`, inspect the exact result with `winget show --id Git.Git`, and only then install if the publisher and source are appropriate. After installation, open a new terminal and run `git --version`. Installation success and command discoverability are separate checks.

## Guided investigation

Create a tool inventory containing tool name, purpose, installed version, discovery command and official source. Use `winget list` and `winget upgrade` for inspection; do not upgrade everything blindly during a learning session. Compare one tool's official installer page with its WinGet package metadata.

## Common mistakes and how to recover

Avoid installing packages based only on a search-result name. Watch for similarly named packages, unofficial publishers and outdated versions. Do not run an installer as administrator unless the task genuinely requires it and the source is trusted.

## Why this matters in open-source engineering

Open-source projects often document required runtime and tool versions. A reproducible setup starts with knowing what is installed, where it came from and which version the project expects.

## Teach it back

Close the notes and explain the concept aloud as if teaching a teammate. Include: (1) the problem this tool or idea solves, (2) the mental model, (3) one concrete example, (4) one failure mode, and (5) how you would verify the result. If the explanation collapses into “I just run this command,” revisit the lesson.

---

## Assigned lecture and learning resources

Watch the assigned material as part of this lesson. The video supports the written teaching; it does not replace the explanation or practical work. Use the specific focus below rather than passively watching an entire course.

- **[Windows Package Manager (WinGet) documentation](https://learn.microsoft.com/en-us/windows/package-manager/winget/)** — Follow Search, Show, Install, List, Upgrade and package-source concepts. This is a documentation-led practical lesson.

**Completion rule:** After watching, close the video and explain the main idea in your own words. Then complete this lesson’s practical task without copying the instructor step by step.
