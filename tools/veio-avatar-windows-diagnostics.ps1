[CmdletBinding()]
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$OutputPath = ""
)

$ErrorActionPreference = "Continue"
$ProjectRoot = [System.IO.Path]::GetFullPath($ProjectRoot)

function Get-CimSafe {
    param([Parameter(Mandatory=$true)][string]$ClassName)
    try {
        return @(Get-CimInstance -ClassName $ClassName -ErrorAction Stop)
    }
    catch {
        return @()
    }
}

function Add-Check {
    param(
        [System.Collections.Generic.List[object]]$Target,
        [string]$Name,
        [string]$Status,
        [string]$Detail
    )
    $Target.Add([pscustomobject]@{
        name = $Name
        status = $Status
        detail = $Detail
    }) | Out-Null
}

$os = Get-CimSafe -ClassName "Win32_OperatingSystem" | Select-Object -First 1
$computer = Get-CimSafe -ClassName "Win32_ComputerSystem" | Select-Object -First 1
$processor = Get-CimSafe -ClassName "Win32_Processor" | Select-Object -First 1
$memoryBytes = 0
if ($computer -and $computer.TotalPhysicalMemory) {
    $memoryBytes = [double]$computer.TotalPhysicalMemory
}
$memoryGb = if ($memoryBytes -gt 0) {
    [math]::Round($memoryBytes / 1GB, 2)
} else { $null }

$gpus = @(Get-CimSafe -ClassName "Win32_VideoController" | ForEach-Object {
    [pscustomobject]@{
        name = [string]$_.Name
        driver_version = [string]$_.DriverVersion
        adapter_ram_bytes = if ($_.AdapterRAM) { [double]$_.AdapterRAM } else { $null }
        video_mode = [string]$_.VideoModeDescription
    }
})

$soundDevices = @(Get-CimSafe -ClassName "Win32_SoundDevice" | ForEach-Object {
    [pscustomobject]@{
        name = [string]$_.Name
        manufacturer = [string]$_.Manufacturer
        status = [string]$_.Status
    }
})

$pythonSourceKind = "PATH fallback"
$projectVenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (Test-Path -LiteralPath $projectVenvPython -PathType Leaf) {
    # Prefer the interpreter that actually runs VEIO source builds. This avoids
    # reporting installed project modules as missing merely because PowerShell
    # was opened outside the activated virtual environment.
    $pythonCommand = [pscustomobject]@{ Source = $projectVenvPython }
    $pythonSourceKind = "VEIO project .venv"
}
else {
    $pythonCommand = Get-Command "python.exe" -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        $pythonCommand = Get-Command "python" -ErrorAction SilentlyContinue
    }
}

# Node/npm are needed only when building the 3D renderer from source. A packaged
# VEIO build already contains the offline page and does not need this toolchain.
$nodeCommand = Get-Command "node.exe" -ErrorAction SilentlyContinue
if (-not $nodeCommand) {
    $nodeCommand = Get-Command "node" -ErrorAction SilentlyContinue
}
$npmCommand = Get-Command "npm.cmd" -ErrorAction SilentlyContinue
if (-not $npmCommand) {
    $npmCommand = Get-Command "npm" -ErrorAction SilentlyContinue
}

function Get-ToolVersion {
    param([object]$CommandInfo)
    if (-not $CommandInfo -or [string]::IsNullOrWhiteSpace([string]$CommandInfo.Source)) {
        return $null
    }
    try {
        $versionLines = @(& $CommandInfo.Source --version 2>$null)
        if ($LASTEXITCODE -eq 0 -and $versionLines.Count -gt 0) {
            return ([string]($versionLines | Select-Object -First 1)).Trim()
        }
    }
    catch {
        return $null
    }
    return $null
}

$nodeVersion = Get-ToolVersion -CommandInfo $nodeCommand
$npmVersion = Get-ToolVersion -CommandInfo $npmCommand
$pythonProbe = $null
$pythonProbeError = $null

if ($pythonCommand) {
    $probeCode = @'
import importlib.util
import json
import platform
import sys

names = [
    "PySide6",
    "PySide6.QtWebEngineWidgets",
    "sounddevice",
    "edge_tts",
    "psutil",
    "faster_whisper",
    "onnxruntime",
    "numpy",
]
modules = {}
for name in names:
    try:
        modules[name] = importlib.util.find_spec(name) is not None
    except Exception:
        modules[name] = False

audio = {"available": modules.get("sounddevice", False), "default_device": None, "devices": []}
if audio["available"]:
    try:
        import sounddevice as sd
        audio["default_device"] = list(sd.default.device) if sd.default.device is not None else None
        for index, item in enumerate(sd.query_devices()):
            inputs = int(item.get("max_input_channels", 0) or 0)
            outputs = int(item.get("max_output_channels", 0) or 0)
            if inputs or outputs:
                audio["devices"].append({
                    "index": index,
                    "name": str(item.get("name", ""))[:140],
                    "input_channels": inputs,
                    "output_channels": outputs,
                    "default_sample_rate": float(item.get("default_samplerate", 0) or 0),
                })
    except Exception as exc:
        audio["error"] = type(exc).__name__

print(json.dumps({
    "python_version": platform.python_version(),
    "python_executable": sys.executable,
    "modules": modules,
    "audio": audio,
}, ensure_ascii=False))
'@
    try {
        $probeLines = @(& $pythonCommand.Source -c $probeCode 2>$null)
        if ($LASTEXITCODE -eq 0 -and $probeLines.Count -gt 0) {
            $pythonProbe = ($probeLines -join [Environment]::NewLine) | ConvertFrom-Json
        }
        else {
            $pythonProbeError = "Python probe exited with code $LASTEXITCODE."
        }
    }
    catch {
        $pythonProbeError = "Python probe failed: $($_.Exception.GetType().Name)"
    }
}

$relativePaths = [ordered]@{
    avatar_page = "modules/avatar3d/dist/index.html"
    avatar_model = "modules/avatar3d/assets/LUNA.glb"
    avatar_source = "modules/avatar3d/src/main.js"
    avatar_package = "modules/avatar3d/package.json"
    avatar_model_preparer = "modules/avatar3d/scripts/prepare-luna-model.mjs"
    avatar_vite_config = "modules/avatar3d/vite.config.js"
    talkinghead_source = "modules/avatar3d/vendor/talkinghead/modules/talkinghead.mjs"
    motion_engine_source = "modules/avatar3d/vendor/motion-engine/src/index.js"
    packaged_exe = "dist/VEIO/VEIO.exe"
    version_file = "VERSION"
}
$fileChecks = [ordered]@{}
foreach ($key in $relativePaths.Keys) {
    $full = Join-Path $ProjectRoot $relativePaths[$key]
    $fileChecks[$key] = [pscustomobject]@{
        exists = [bool](Test-Path -LiteralPath $full -PathType Leaf)
        relative_path = $relativePaths[$key]
        size_bytes = if (Test-Path -LiteralPath $full -PathType Leaf) {
            (Get-Item -LiteralPath $full).Length
        } else { $null }
    }
}

$veioProcesses = @(Get-Process -Name "VEIO" -ErrorAction SilentlyContinue | ForEach-Object {
    [pscustomobject]@{
        process_id = $_.Id
        launch_type = "packaged"
        working_set_mb = [math]::Round($_.WorkingSet64 / 1MB, 1)
        private_memory_mb = [math]::Round($_.PrivateMemorySize64 / 1MB, 1)
        cpu_seconds = [math]::Round($_.CPU, 1)
    }
})
$sourcePythonProcesses = @(Get-CimSafe -ClassName "Win32_Process" | Where-Object {
    ($_.Name -ieq "python.exe" -or $_.Name -ieq "pythonw.exe") -and
    $_.CommandLine -match '(?i)main\.py(?:\s|$)'
} | ForEach-Object {
    try {
        $sourceProcess = Get-Process -Id ([int]$_.ProcessId) -ErrorAction Stop
        [pscustomobject]@{
            process_id = $sourceProcess.Id
            launch_type = "python_source"
            working_set_mb = [math]::Round($sourceProcess.WorkingSet64 / 1MB, 1)
            private_memory_mb = [math]::Round($sourceProcess.PrivateMemorySize64 / 1MB, 1)
            cpu_seconds = [math]::Round($sourceProcess.CPU, 1)
        }
    }
    catch {
        $null
    }
})
$veioProcesses += $sourcePythonProcesses

$checks = [System.Collections.Generic.List[object]]::new()
$osLabel = if ($os) { "$($os.Caption) · build $($os.BuildNumber)" } else { "Windows version unavailable" }
Add-Check $checks "windows" $(if ($os) { "pass" } else { "warn" }) $osLabel
Add-Check $checks "ram" $(if ($memoryGb -ge 8) { "pass" } elseif ($memoryGb) { "warn" } else { "unknown" }) $(if ($memoryGb) { "$memoryGb GB physical RAM" } else { "RAM could not be read" })
Add-Check $checks "gpu" $(if ($gpus.Count -gt 0) { "pass" } else { "warn" }) $(if ($gpus.Count -gt 0) { ($gpus | ForEach-Object { $_.name }) -join "; " } else { "No display adapter was returned" })
Add-Check $checks "python" $(if ($pythonCommand) { "pass" } else { "fail" }) $(if ($pythonCommand) { "${pythonSourceKind}: $($pythonCommand.Source)" } else { "python.exe not found on PATH or project .venv" })

$nodeMajor = 0
if ($nodeVersion -match "^[vV]?(\d+)") {
    $nodeMajor = [int]$Matches[1]
}
Add-Check $checks "node_js" $(if ($nodeMajor -ge 22) { "pass" } else { "warn" }) $(if ($nodeVersion) { "Node.js $nodeVersion; source builds require 22 or newer" } else { "Node.js 22+ not detected; required only to build the 3D renderer from source, not to run a prebuilt package" })
Add-Check $checks "npm" $(if ($npmVersion) { "pass" } else { "warn" }) $(if ($npmVersion) { "npm $npmVersion" } else { "npm not detected; required only for source builds" })

if ($pythonProbe) {
    foreach ($moduleName in @("PySide6", "PySide6.QtWebEngineWidgets", "sounddevice", "edge_tts", "psutil")) {
        $moduleProperty = $pythonProbe.modules.PSObject.Properties[$moduleName]
        $isPresent = [bool]($moduleProperty -and $moduleProperty.Value)
        $status = if ($isPresent) { "pass" } else { "warn" }
        Add-Check $checks ("python_module:" + $moduleName) $status $(if ($isPresent) { "available" } else { "not available in this Python environment" })
    }
    $audioCount = @($pythonProbe.audio.devices).Count
    Add-Check $checks "audio_devices" $(if ($audioCount -gt 0) { "pass" } else { "warn" }) "$audioCount input/output endpoint(s) enumerated; no recording or playback was performed"
}
else {
    Add-Check $checks "python_modules" "unknown" $(if ($pythonProbeError) { $pythonProbeError } else { "Python diagnostics unavailable" })
}

foreach ($key in @("avatar_page", "avatar_source", "avatar_package", "avatar_model_preparer", "avatar_vite_config", "talkinghead_source", "motion_engine_source")) {
    $exists = [bool]$fileChecks[$key].exists
    Add-Check $checks ("project_file:" + $key) $(if ($exists) { "pass" } else { "warn" }) $relativePaths[$key]
}
if ($fileChecks.avatar_model.exists) {
    Add-Check $checks "prepared_avatar_model" "pass" "The local source cache modules/avatar3d/assets/LUNA.glb is present."
}
elseif ($fileChecks.avatar_page.exists) {
    # The default 4.27 MiB model is inlined into the built offline page by Vite.
    # Therefore the ignored source cache is normally absent in a packaged build.
    Add-Check $checks "prepared_avatar_model" "unknown" "The built offline avatar page exists. Its pinned GLB is expected to be embedded in that page; confirm model readiness in the VEIO avatar status rather than expecting a separate LUNA.glb file."
}
else {
    Add-Check $checks "prepared_avatar_model" "warn" "Neither a prepared source model cache nor a built offline avatar page is present. For source builds, run npm run build inside modules/avatar3d; the first preparation may fetch the pinned 4.27 MiB model."
}
Add-Check $checks "running_veio" $(if ($veioProcesses.Count -gt 0) { "pass" } else { "warn" }) "$($veioProcesses.Count) VEIO process(es) detected"

$report = [ordered]@{
    schema_version = 1
    generated_at = (Get-Date).ToString("o")
    purpose = "Read-only Windows device and VEIO avatar readiness diagnostics"
    machine = [ordered]@{
        windows_caption = if ($os) { [string]$os.Caption } else { $null }
        windows_version = if ($os) { [string]$os.Version } else { $null }
        windows_build = if ($os) { [string]$os.BuildNumber } else { $null }
        manufacturer = if ($computer) { [string]$computer.Manufacturer } else { $null }
        model = if ($computer) { [string]$computer.Model } else { $null }
        processor = if ($processor) { [string]$processor.Name } else { $null }
        physical_ram_gb = $memoryGb
        display_adapters = $gpus
        sound_devices = $soundDevices
    }
    python = $pythonProbe
    python_source_kind = $pythonSourceKind
    python_probe_error = $pythonProbeError
    node = [ordered]@{
        available = [bool]$nodeCommand
        executable = if ($nodeCommand) { [string]$nodeCommand.Source } else { $null }
        version = $nodeVersion
        required_for = "source_build_only"
    }
    npm = [ordered]@{
        available = [bool]$npmCommand
        executable = if ($npmCommand) { [string]$npmCommand.Source } else { $null }
        version = $npmVersion
        required_for = "source_build_only"
    }
    project_files = $fileChecks
    running_veio = $veioProcesses
    checks = @($checks)
    limitations = @(
        "This script does not record from the microphone or play a test sound.",
        "It does not launch VEIO, modify settings, install packages, download models, or change Windows audio devices.",
        "Visual avatar quality, lip-sync quality, gesture fit, and 10-minute stability must be checked manually in the acceptance runbook."
    )
}

if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    $logDirectory = Join-Path $ProjectRoot "logs"
    if (-not (Test-Path -LiteralPath $logDirectory)) {
        New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $OutputPath = Join-Path $logDirectory "veio-avatar-windows-diagnostics-$stamp.json"
}
else {
    $outputDirectory = Split-Path -Parent ([System.IO.Path]::GetFullPath($OutputPath))
    if ($outputDirectory -and -not (Test-Path -LiteralPath $outputDirectory)) {
        New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
    }
}

$report | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $OutputPath -Encoding UTF8

Write-Host ""
Write-Host "VEIO / LUNA Windows diagnostics"
Write-Host "--------------------------------"
Write-Host "Device: $osLabel"
Write-Host "RAM: $(if ($memoryGb) { "$memoryGb GB" } else { "unknown" })"
Write-Host "GPU: $(if ($gpus.Count -gt 0) { ($gpus | ForEach-Object { $_.name }) -join '; ' } else { "unknown" })"
Write-Host "Sound devices: $($soundDevices.Count)"
Write-Host "VEIO running: $($veioProcesses.Count -gt 0)"
Write-Host "Report: $OutputPath"
Write-Host ""
Write-Host "Read-only diagnostics only; no recording, playback, installation, or settings changes were performed."
