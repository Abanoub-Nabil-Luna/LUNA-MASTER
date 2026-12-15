# Run the visible VEIO Qt UI smoke test on the current Windows desktop.
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$Python = $null
$PythonPrefix = @()

if (Test-Path $VenvPython) {
    $Python = $VenvPython
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $Python = (Get-Command py).Source
    $PythonPrefix = @("-3.11")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $Python = (Get-Command python).Source
} else {
    throw "Python 3.11 was not found. Install Python 3.11 or create .venv first."
}

Write-Host "Python: $Python $($PythonPrefix -join ' ')" -ForegroundColor Cyan
& $Python @PythonPrefix -c "import PySide6, PySide6.QtTest; print('PySide6', PySide6.__version__)"
if ($LASTEXITCODE -ne 0) {
    throw "PySide6 is missing in this Python environment. Install the app requirements in this environment, then rerun."
}

# Use the real Windows Qt platform plugin. Do not force the offscreen plugin.
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

$Output = Join-Path $RepoRoot "artifacts\windows-ui-smoke"
& $Python @PythonPrefix (Join-Path $RepoRoot "scripts\windows_ui_smoke.py") --output $Output --pause --require-blur
$ExitCode = $LASTEXITCODE

Write-Host ""
Write-Host "Report: $Output\windows-ui-smoke-report.json" -ForegroundColor Cyan
Write-Host "Screenshots:" -ForegroundColor Cyan
Get-ChildItem $Output -Filter "*.png" -ErrorAction SilentlyContinue |
    Select-Object Name, Length, LastWriteTime |
    Format-Table -AutoSize

if ($ExitCode -ne 0) {
    throw "VEIO Windows UI smoke test failed. Open the JSON report and screenshots shown above."
}
Write-Host "VEIO Windows UI smoke test passed." -ForegroundColor Green
