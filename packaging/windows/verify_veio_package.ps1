[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PackageDirectory
)

$ErrorActionPreference = "Stop"

$RepositoryRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\..")).Path
$PackageDirectory = (Resolve-Path -LiteralPath $PackageDirectory).Path

$RequiredRelativePaths = @(
    "VEIO.exe",
    "data/catalogs/LOKY_ARCHITECTURE_MANIFEST_AR.json",
    "modules/avatar3d/dist/index.html",
    "modules/avatar3d/vendor/motion-engine/src/facs.json",
    "assets/luna_avatar/viewer.bundle.js",
    "Start_VEIO.bat",
    "README_FIRST_AR.txt",
    "check_device_requirements.ps1",
    ".env.example",
    "VERSION",
    "VERSION_INFO_AR.txt",
    "measure_performance.ps1",
    "THIRD_PARTY_LICENSES/duckdb-MIT.txt"
)

foreach ($relativePath in $RequiredRelativePaths) {
    $candidate = Join-Path $PackageDirectory $relativePath
    if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
        throw "Required VEIO package file is missing: $relativePath"
    }
}

# SkillRegistry accepts direct child folders containing exactly SKILL.md.
# Keep package verification aligned with that runtime discovery contract.
$SourceSkillsRoot = Join-Path $RepositoryRoot "skills"
$PackageSkillsRoot = Join-Path $PackageDirectory "skills"
$SourceSkillFolders = @(
    Get-ChildItem -LiteralPath $SourceSkillsRoot -Directory -Force |
        Where-Object {
            Test-Path -LiteralPath (Join-Path $_.FullName "SKILL.md") -PathType Leaf
        }
)
if ($SourceSkillFolders.Count -eq 0) {
    throw "No bundled SKILL.md files were found in the source skills directory."
}

$SkillFilesVerified = 0
foreach ($folder in $SourceSkillFolders) {
    # Verify every file owned by a bundled skill, including references/ and
    # assets/, not just SKILL.md. PyInstaller collects the complete skills tree.
    $sourceFiles = @(
        Get-ChildItem -LiteralPath $folder.FullName -Recurse -File -Force
    )
    foreach ($sourceFile in $sourceFiles) {
        $skillRootPrefix = $folder.FullName
        $directorySeparator = [System.IO.Path]::DirectorySeparatorChar.ToString()
        if (-not $skillRootPrefix.EndsWith($directorySeparator)) {
            $skillRootPrefix += $directorySeparator
        }
        $withinSkill = $sourceFile.FullName.Substring($skillRootPrefix.Length)
        $relativeSkillPath = Join-Path $folder.Name $withinSkill
        $packagedFile = Join-Path $PackageSkillsRoot $relativeSkillPath
        if (-not (Test-Path -LiteralPath $packagedFile -PathType Leaf)) {
            throw "Bundled skill file is missing from the VEIO package: $relativeSkillPath"
        }
        $sourceHash = (Get-FileHash -LiteralPath $sourceFile.FullName -Algorithm SHA256).Hash
        $packageHash = (Get-FileHash -LiteralPath $packagedFile -Algorithm SHA256).Hash
        if ($sourceHash -ne $packageHash) {
            throw "Bundled skill file content mismatch: $relativeSkillPath"
        }
        $SkillFilesVerified++
    }
}
Write-Host "Verified $($SourceSkillFolders.Count) bundled skills and $SkillFilesVerified skill files."

$SourceLicensesRoot = Join-Path $RepositoryRoot "THIRD_PARTY_LICENSES"
$PackageLicensesRoot = Join-Path $PackageDirectory "THIRD_PARTY_LICENSES"
$SourceLicenses = @(
    Get-ChildItem -LiteralPath $SourceLicensesRoot -File -Force
)
if ($SourceLicenses.Count -eq 0) {
    throw "No third-party license notices were found in the source tree."
}
foreach ($license in $SourceLicenses) {
    $target = Join-Path $PackageLicensesRoot $license.Name
    if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
        throw "Required third-party license notice is missing: $($license.Name)"
    }
    $sourceHash = (Get-FileHash -LiteralPath $license.FullName -Algorithm SHA256).Hash
    $packageHash = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
    if ($sourceHash -ne $packageHash) {
        throw "Third-party license notice content mismatch: $($license.Name)"
    }
}

$SourceVersion = (Get-Content -LiteralPath (Join-Path $RepositoryRoot "VERSION") -Raw).Trim()
$PackageVersion = (Get-Content -LiteralPath (Join-Path $PackageDirectory "VERSION") -Raw).Trim()
if ($SourceVersion -ne $PackageVersion) {
    throw "VERSION mismatch: package=$PackageVersion source=$SourceVersion"
}

Write-Host "Packaged VEIO version: $PackageVersion"
Write-Host "Verified $($SourceLicenses.Count) third-party license notices."
Write-Host "VEIO package verification passed: $PackageDirectory"
