[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$FbxPath,

    [string]$BlenderPath,

    [string]$ReportPath,

    [switch]$SkipAnimation,

    [switch]$Force
)

$ErrorActionPreference = "Stop"

$sourceItem = Get-Item -LiteralPath $FbxPath -ErrorAction Stop
if ($sourceItem.PSIsContainer -or $sourceItem.Extension -ine ".fbx") {
    throw "FbxPath must point to an existing .fbx file."
}
$sourcePath = $sourceItem.FullName

$scriptPath = Join-Path $PSScriptRoot "..\modules\avatar3d\tools\blender\inspect-metaperson-fbx.py"
$scriptPath = [System.IO.Path]::GetFullPath($scriptPath)
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
    throw "VEIO MetaPerson inspection script was not found: $scriptPath"
}

if (-not $BlenderPath) {
    $command = Get-Command "blender.exe" -ErrorAction SilentlyContinue
    if (-not $command) {
        $command = Get-Command "blender" -ErrorAction SilentlyContinue
    }
    if ($command) {
        $BlenderPath = $command.Source
    }
}
if (-not $BlenderPath) {
    $roots = @(
        (Join-Path $env:ProgramFiles "Blender Foundation"),
        (Join-Path $env:LOCALAPPDATA "Programs\Blender Foundation")
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }
    foreach ($root in $roots) {
        $found = Get-ChildItem -LiteralPath $root -Filter "blender.exe" -File -Recurse -ErrorAction SilentlyContinue |
            Sort-Object FullName -Descending |
            Select-Object -First 1
        if ($found) {
            $BlenderPath = $found.FullName
            break
        }
    }
}
if (-not $BlenderPath -or -not (Test-Path -LiteralPath $BlenderPath -PathType Leaf)) {
    throw "Blender was not found. Pass -BlenderPath with the full path to blender.exe. No software was installed."
}

if (-not $ReportPath) {
    $ReportPath = Join-Path $sourceItem.DirectoryName ($sourceItem.BaseName + ".veio-preflight.json")
}
$ReportPath = [System.IO.Path]::GetFullPath($ReportPath)
if ($ReportPath -eq $sourcePath) {
    throw "ReportPath cannot overwrite the original FBX."
}
if ((Test-Path -LiteralPath $ReportPath) -and -not $Force) {
    throw "Report already exists: $ReportPath. Choose another -ReportPath or pass -Force to replace the report."
}

$sourceHashBefore = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash
$arguments = @(
    "--background",
    "--python", $scriptPath,
    "--",
    "--input", $sourcePath,
    "--output", $ReportPath
)
if ($SkipAnimation) {
    $arguments += "--skip-animation"
}

Write-Host "Blender: $BlenderPath"
Write-Host "Source FBX: $sourcePath"
Write-Host "Report: $ReportPath"
Write-Host "The FBX will be inspected in a temporary Blender scene; no conversion or source edit is requested."

& $BlenderPath @arguments
$blenderExitCode = $LASTEXITCODE
if ($blenderExitCode -ne 0) {
    throw "Blender preflight failed with exit code $blenderExitCode."
}
if (-not (Test-Path -LiteralPath $ReportPath -PathType Leaf)) {
    throw "Blender returned success but no JSON report was created."
}

$sourceHashAfter = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash
if ($sourceHashBefore -ne $sourceHashAfter) {
    throw "Safety check failed: the source FBX hash changed during inspection."
}

$report = Get-Content -LiteralPath $ReportPath -Raw | ConvertFrom-Json
if ($report.source.sha256 -ne $sourceHashBefore) {
    throw "The report's source SHA-256 does not match the original FBX."
}

Write-Host ""
Write-Host "Preflight completed. Original FBX SHA-256 is unchanged."
Write-Host ("Candidate for final GLB validation: " + [string]$report.readiness.candidate_for_final_glb_contract)
Write-Host ("Report: " + $ReportPath)
