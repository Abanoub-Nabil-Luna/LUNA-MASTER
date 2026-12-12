[CmdletBinding()]
param(
    [string]$BlenderPath = "",
    [string]$OutputDirectory = ""
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$AvatarRoot = Join-Path $RepoRoot "modules/avatar3d"
$SourceCommit = "c1f1fa8f01524d60197c4d65306349e266d339cb"
$OutputRoot = if ($OutputDirectory) {
    [System.IO.Path]::GetFullPath($OutputDirectory)
} else {
    Join-Path $RepoRoot "build/attractor-local"
}
$SourceDirectory = Join-Path $OutputRoot "source"

$Assets = @(
    @{
        Name = "attractor_mechanic_tpose.fbx"
        RelativePath = "assets/rigs/attractor_mechanic_tpose.fbx"
        Size = 21690956
        GitBlobSha1 = "611c60c0fca0fcc0b4dae0b7a12cc6fdce85602e"
    },
    @{
        Name = "attractor_mechanic_tpose.png"
        RelativePath = "assets/rigs/attractor_mechanic_tpose.png"
        Size = 17261422
        GitBlobSha1 = "76fd605c8f0b157b70389f1ba53b3837b195a231"
    }
)

function Get-GitBlobSha1([byte[]]$Bytes) {
    $headerText = "blob {0}" -f $Bytes.Length
    $header = [System.Text.Encoding]::ASCII.GetBytes($headerText + [char]0)
    $stream = New-Object System.IO.MemoryStream
    $sha1 = [System.Security.Cryptography.SHA1]::Create()
    try {
        $stream.Write($header, 0, $header.Length)
        $stream.Write($Bytes, 0, $Bytes.Length)
        $digest = $sha1.ComputeHash($stream.ToArray())
        return ([System.BitConverter]::ToString($digest)).Replace("-", "").ToLowerInvariant()
    }
    finally {
        $sha1.Dispose()
        $stream.Dispose()
    }
}

function Assert-LastExitCode([string]$StepName) {
    if ($LASTEXITCODE -ne 0) {
        throw "$StepName failed with exit code $LASTEXITCODE."
    }
}

function Resolve-Blender([string]$RequestedPath) {
    if ($RequestedPath) {
        $resolved = (Resolve-Path $RequestedPath -ErrorAction Stop).Path
        if (-not (Test-Path $resolved -PathType Leaf)) {
            throw "Blender executable not found: $resolved"
        }
        return $resolved
    }
    $command = Get-Command blender -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }
    throw "Blender was not found. Install Blender 4.5+ separately or pass -BlenderPath. This script does not download Blender."
}

function Get-VerifiedAsset($Asset) {
    $destination = Join-Path $SourceDirectory $Asset.Name
    if (-not (Test-Path $destination -PathType Leaf)) {
        $url = "https://raw.githubusercontent.com/s0ck3t/VideoIntoBlenderModel/$SourceCommit/$($Asset.RelativePath)"
        Write-Host "Downloading pinned source: $($Asset.Name)"
        Invoke-WebRequest -Uri $url -OutFile $destination -UseBasicParsing
    }

    $bytes = [System.IO.File]::ReadAllBytes($destination)
    if ($bytes.Length -ne $Asset.Size) {
        throw "$($Asset.Name) size mismatch. Expected $($Asset.Size); received $($bytes.Length)."
    }
    $actualHash = Get-GitBlobSha1 -Bytes $bytes
    if ($actualHash -ne $Asset.GitBlobSha1) {
        throw "$($Asset.Name) Git blob SHA-1 mismatch. Expected $($Asset.GitBlobSha1); received $actualHash."
    }
    Write-Host "Verified $($Asset.Name): $($bytes.Length) bytes; Git blob $actualHash"
    return $destination
}

try {
    $Blender = Resolve-Blender $BlenderPath

    $nodeCommand = Get-Command node -ErrorAction SilentlyContinue
    if (-not $nodeCommand) {
        throw "Node.js 22+ is required for the GLB sparse optimizer and validator."
    }
    $nodeVersionText = (& $nodeCommand.Source --version).Trim()
    $nodeMajor = [int](($nodeVersionText -replace '^v', '').Split('.')[0])
    if ($nodeMajor -lt 22) {
        throw "Node.js 22+ is required; detected $nodeVersionText."
    }

    New-Item -ItemType Directory -Force -Path $SourceDirectory | Out-Null
    New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null

    $FbxPath = Get-VerifiedAsset -Asset ($Assets[0])
    $TexturePath = Get-VerifiedAsset -Asset ($Assets[1])
    $Preflight = Join-Path $OutputRoot "attractor-preflight.json"
    $Preview = Join-Path $OutputRoot "attractor-preview.png"
    $RawGlb = Join-Path $OutputRoot "LUNA-Attractor-raw.glb"
    $SparsedGlb = Join-Path $OutputRoot "LUNA-Attractor-sparsed.glb"
    $CandidateGlb = Join-Path $OutputRoot "LUNA-Attractor.glb"

    Push-Location $RepoRoot
    try {
        Write-Host "[1/6] Read-only FBX preflight"
        $preflightArgs = @(
            "--background", "--python",
            (Join-Path $AvatarRoot "tools/blender/inspect-metaperson-fbx.py"),
            "--", "--input", $FbxPath, "--output", $Preflight, "--skip-animation"
        )
        & $Blender @preflightArgs
        Assert-LastExitCode "FBX preflight"

        Write-Host "[2/6] Render source preview"
        $previewArgs = @(
            "--background", "--python",
            (Join-Path $AvatarRoot "tools/blender/render-fbx-preview.py"),
            "--", "--input", $FbxPath, "--output", $Preview
        )
        & $Blender @previewArgs
        Assert-LastExitCode "FBX preview"

        Write-Host "[3/6] Convert FBX to a raw LUNA candidate GLB"
        $convertArgs = @(
            "--background", "--python",
            (Join-Path $AvatarRoot "tools/blender/convert-attractor-to-luna.py"),
            "--", "--input", $FbxPath, "--output", $RawGlb,
            "--max-texture-edge", "1024", "--force"
        )
        & $Blender @convertArgs
        Assert-LastExitCode "Blender conversion"

        Write-Host "[4/6] Sparse-optimize facial morph accessors"
        & $nodeCommand.Source (Join-Path $AvatarRoot "scripts/sparsify-morph-targets.mjs") $RawGlb $SparsedGlb
        Assert-LastExitCode "Sparse morph optimization"

        Write-Host "[5/6] Quantize skin attributes into the runtime budget"
        & $nodeCommand.Source (Join-Path $AvatarRoot "scripts/quantize-luna-skin-attributes.mjs") $SparsedGlb $CandidateGlb
        Assert-LastExitCode "Skin attribute quantization"

        Write-Host "[6/6] Run VEIO's strict final GLB contract"
        & $nodeCommand.Source (Join-Path $AvatarRoot "scripts/validate-luna-final-model.mjs") $CandidateGlb
        Assert-LastExitCode "Final GLB validation"

        $candidateInfo = Get-Item $CandidateGlb
        if ($candidateInfo.Length -gt 10MB) {
            throw "Candidate GLB exceeds VEIO's 10 MiB budget ($($candidateInfo.Length) bytes)."
        }

        Write-Host "Candidate conversion passed the structural GLB contract."
        Write-Host "Candidate: $CandidateGlb"
        Write-Host "Preview:   $Preview"
        Write-Host "Preflight: $Preflight"
        Write-Host "Important: this does not replace assets/LUNA.glb. Visual, Arabic lip-sync, and Windows runtime acceptance remain required."
    }
    finally {
        Pop-Location
    }
}
catch {
    Write-Error $_
    exit 1
}
