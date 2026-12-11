[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$FbxPath,

    [string]$BlenderPath,

    [string]$OutputPath,

    [switch]$SkipAnimation,

    [switch]$Force
)

$ErrorActionPreference = "Stop"

$sourceItem = Get-Item -LiteralPath $FbxPath -ErrorAction Stop
if ($sourceItem.PSIsContainer -or $sourceItem.Extension -ine ".fbx") {
    throw "FbxPath must point to an existing .fbx file."
}
$sourcePath = $sourceItem.FullName

if (-not $OutputPath) {
    $OutputPath = Join-Path $sourceItem.DirectoryName ($sourceItem.BaseName + ".veio-work.blend")
}
$OutputPath = [System.IO.Path]::GetFullPath($OutputPath)
$manifestPath = $OutputPath + ".json"

if ($OutputPath -eq $sourcePath) {
    throw "OutputPath cannot overwrite the original FBX."
}
if ((Test-Path -LiteralPath $OutputPath) -and -not $Force) {
    throw "Working copy already exists: $OutputPath. Choose another path or pass -Force."
}
if ((Test-Path -LiteralPath $manifestPath) -and -not $Force) {
    throw "Working-copy manifest already exists: $manifestPath. Choose another path or pass -Force."
}
if ([System.IO.Path]::GetExtension($OutputPath) -ine ".blend") {
    throw "OutputPath must use the .blend extension."
}

$scriptPath = Join-Path $PSScriptRoot "..\modules\avatar3d\tools\blender\prepare-metaperson-workcopy.py"
$scriptPath = [System.IO.Path]::GetFullPath($scriptPath)
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
    throw "VEIO work-copy script was not found: $scriptPath"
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

$sourceHashBefore = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash
$arguments = @(
    "--background",
    "--python", $scriptPath,
    "--",
    "--input", $sourcePath,
    "--output", $OutputPath
)
if ($SkipAnimation) {
    $arguments += "--skip-animation"
}
if ($Force) {
    $arguments += "--force"
}

Write-Host "Blender: $BlenderPath"
Write-Host "Source FBX: $sourcePath"
Write-Host "Separate work copy: $OutputPath"
Write-Host "Manifest: $manifestPath"
Write-Host "No renaming, rigging, morph generation or repair will be performed."

& $BlenderPath @arguments
$blenderExitCode = $LASTEXITCODE
if ($blenderExitCode -ne 0) {
    throw "Blender work-copy creation failed with exit code $blenderExitCode."
}
if (-not (Test-Path -LiteralPath $OutputPath -PathType Leaf)) {
    throw "Blender returned success but no .blend working copy was created."
}
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw "Blender returned success but the provenance manifest was not created."
}

$sourceHashAfter = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash
if ($sourceHashBefore -ne $sourceHashAfter) {
    throw "Safety check failed: the original FBX SHA-256 changed during work-copy creation."
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
if ($manifest.source.sha256 -ne $sourceHashBefore -or $manifest.source.source_is_modified -ne $false) {
    throw "The work-copy manifest does not match the unchanged source FBX."
}
if ($manifest.work_copy.absolute_path -ne $OutputPath) {
    throw "The work-copy manifest points to a different output path."
}

Write-Host ""
Write-Host "Separate Blender working copy created and verified."
Write-Host ("Source FBX SHA-256 unchanged: " + $sourceHashAfter)
Write-Host ("Working copy: " + $OutputPath)
Write-Host ("Manifest: " + $manifestPath)
