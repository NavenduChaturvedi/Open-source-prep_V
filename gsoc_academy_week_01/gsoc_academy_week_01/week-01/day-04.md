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
