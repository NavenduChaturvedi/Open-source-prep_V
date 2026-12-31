[CmdletBinding()]
param(
    [string]$DesktopDir = "",
    [switch]$Gui,
    [switch]$Console
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvDir = Join-Path $projectRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
$venvPythonw = Join-Path $venvDir "Scripts\pythonw.exe"
$requirements = Join-Path $projectRoot "requirements.txt"
$launcher = Join-Path $projectRoot "launcher.py"
$appScript = Join-Path $projectRoot "app.py"
$icon = Join-Path $projectRoot "academy\static\brand\favicon.ico"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor DarkCyan
}

function Get-PythonCandidate {
    param(
        [string]$Command,
        [string[]]$PrefixArgs = @()
    )

    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $output = & $Command @PrefixArgs -c "import sys; print(sys.version_info[0]); print(sys.version_info[1])" 2>$null
        if ($LASTEXITCODE -ne 0) {
            return $null
        }
        $lines = @($output)
        if ($lines.Count -lt 2) {
            return $null
        }
        return [pscustomobject]@{
            Command    = $Command
            PrefixArgs = $PrefixArgs
            Major      = [int]$lines[0]
            Minor      = [int]$lines[1]
        }
    }
    catch {
        return $null
    }
    finally {
        $ErrorActionPreference = $previous
    }
}

function Test-PythonVersion {
    param([string]$PythonPath)

    if (-not (Test-Path -LiteralPath $PythonPath)) {
        return $false
    }
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $PythonPath -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    }
    catch {
        return $false
    }
    finally {
        $ErrorActionPreference = $previous
    }
}

function Test-Tkinter {
    param([string]$PythonPath)

    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $PythonPath -c "import tkinter" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    }
    catch {
        return $false
    }
    finally {
        $ErrorActionPreference = $previous
    }
}

function Find-BootstrapPython {
    $candidates = @()
    if (Get-Command "py" -ErrorAction SilentlyContinue) {
        $candidates += [pscustomobject]@{ Command = "py"; PrefixArgs = @("-3") }
    }
    foreach ($name in @("python", "python3")) {
        if (Get-Command $name -ErrorAction SilentlyContinue) {
            $candidates += [pscustomobject]@{ Command = $name; PrefixArgs = @() }
        }
    }

    $foundOldVersion = $false
    foreach ($candidate in $candidates) {
        $info = Get-PythonCandidate -Command $candidate.Command -PrefixArgs $candidate.PrefixArgs
        if ($null -eq $info) {
            continue
        }
        if (($info.Major -lt 3) -or (($info.Major -eq 3) -and ($info.Minor -lt 11))) {
            $foundOldVersion = $true
            continue
        }
        return $info
    }

    if ($foundOldVersion) {
        throw "Python 3.11 or newer is required, but only an older Python version was found. Install Python 3.11+ from https://www.python.org/downloads/windows/ (with Tcl/Tk) and run setup again."
    }
    throw "Python was not found. Install Python 3.11 or newer from https://www.python.org/downloads/windows/ and make sure 'Add python.exe to PATH' (or the Python Launcher) is enabled, then run setup again."
}

if ($Gui) {
    try {
        if (Test-PythonVersion $venvPython) {
            $python = $venvPython
            $prefix = @()
        } else {
            $bootstrap = Find-BootstrapPython
            $python = $bootstrap.Command
            $prefix = $bootstrap.PrefixArgs
        }
        $options = @("--setup")
        if ($DesktopDir) { $options += @("--desktop-dir", $DesktopDir) }
        & $python @prefix $launcher @options
        if ($LASTEXITCODE -ne 0) {
            throw "Could not open setup. Check that launcher.py is present and Python includes Tcl/Tk. Run setup_windows.bat -Console for details."
        }
        return
    } catch {
        Add-Type -AssemblyName System.Windows.Forms
        [void][System.Windows.Forms.MessageBox]::Show($_.Exception.Message, "LUMORA setup", "OK", "Error")
        exit 1
    }
}

[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Write-Host ""
Write-Host "LUMORA - Windows setup" -ForegroundColor White
Write-Host "Project: $projectRoot"

if (-not (Test-Path -LiteralPath $appScript)) {
    throw "app.py was not found in $projectRoot. Run setup_windows.bat from the project folder."
}
if (-not (Test-Path -LiteralPath $launcher)) {
    throw "launcher.py was not found in $projectRoot. The project checkout may be incomplete."
}
if (-not (Test-Path -LiteralPath $requirements)) {
    throw "requirements.txt was not found in $projectRoot. The project checkout may be incomplete."
}
if (-not (Test-Path -LiteralPath $icon)) {
    throw "The LUMORA icon was not found at $icon. The project checkout may be incomplete."
}

Write-Step "Checking Python and the project virtual environment"
if (Test-Path -LiteralPath $venvPython) {
    if (-not (Test-PythonVersion $venvPython)) {
        throw "The existing .venv interpreter at $venvPython is not Python 3.11 or newer (or could not be run). Upgrade Python, or remove .venv and run setup again."
    }
    Write-Host "Using existing virtual environment: $venvDir"
}
else {
    $bootstrap = Find-BootstrapPython
    Write-Host ("Using Python {0}.{1} from {2} to create .venv" -f $bootstrap.Major, $bootstrap.Minor, $bootstrap.Command)
    $prefix = $bootstrap.PrefixArgs
    & $bootstrap.Command @prefix -m venv $venvDir
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the virtual environment at $venvDir."
    }
    if (-not (Test-PythonVersion $venvPython)) {
        throw "The virtual environment was created, but $venvPython is missing or did not run correctly."
    }
}

if (-not (Test-Tkinter $venvPython)) {
    throw "Tkinter is not available in $venvPython. Reinstall the standard Windows build of Python 3.11+ from python.org with the 'tcl/tk and IDLE' option, then run setup again."
}
if (-not (Test-Path -LiteralPath $venvPythonw)) {
    throw "pythonw.exe was not found in $venvDir\Scripts. Remove the .venv folder and run setup again to rebuild the virtual environment."
}

Write-Step "Installing runtime dependencies"
& $venvPython -m pip install --disable-pip-version-check -r $requirements
if ($LASTEXITCODE -ne 0) {
    throw "Installing the runtime dependencies failed. Check your internet connection and the output above, then run setup again."
}

Write-Step "Checking that LUMORA starts successfully"
& $venvPython $launcher --check
if ($LASTEXITCODE -ne 0) {
    throw "The application installation check failed. Review the output above and try again."
}

Write-Step "Creating the desktop shortcut"
if ([string]::IsNullOrWhiteSpace($DesktopDir)) {
    $DesktopDir = [Environment]::GetFolderPath("Desktop")
}
if ([string]::IsNullOrWhiteSpace($DesktopDir)) {
    throw "The Windows Desktop folder could not be located. Pass -DesktopDir to choose a folder for the shortcut."
}
if (-not (Test-Path -LiteralPath $DesktopDir)) {
    New-Item -ItemType Directory -Path $DesktopDir -Force | Out-Null
}

$shortcutPath = Join-Path $DesktopDir "LUMORA.lnk"
$shell = New-Object -ComObject WScript.Shell
try {
    $shortcut = $shell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $venvPythonw
    $shortcut.Arguments = '"' + $launcher + '"'
    $shortcut.WorkingDirectory = $projectRoot
    $shortcut.IconLocation = "$icon,0"
    $shortcut.Description = "Launch LUMORA"
    $shortcut.WindowStyle = 1
    $shortcut.Save()
}
finally {
    if ($null -ne $shell) {
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($shell)
    }
}

if (-not (Test-Path -LiteralPath $shortcutPath)) {
    throw "The shortcut could not be created at $shortcutPath."
}

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Desktop shortcut: $shortcutPath"
Write-Host "Double-click 'LUMORA' to open the deployed app in your browser."
Write-Host "The launcher opens https://open-source-prepv-production.up.railway.app"
Write-Host "and does not start a local server."
