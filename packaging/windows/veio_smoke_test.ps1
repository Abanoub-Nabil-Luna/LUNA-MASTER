[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PackageDirectory,

    [ValidateRange(10, 120)]
    [int]$TimeoutSeconds = 30
)

$ErrorActionPreference = "Stop"
$ReportPath = Join-Path (Get-Location).Path "VEIO-startup-smoke.txt"
$Report = [System.Collections.Generic.List[string]]::new()
$TempDirectory = $null
$Process = $null
$StartupHealthy = $false
$StartupMarkerObserved = $false
$StartupMarkerObservedAt = 0.0
$DiagnosticsPrinted = $false

function Save-SmokeReport {
    $Report | Set-Content -LiteralPath $ReportPath -Encoding UTF8
}

function Write-SmokeReportToLog {
    # Always dump the full smoke report into the CI log. Artifact uploads can
    # fail (storage quota); the log itself is the last-resort evidence channel.
    Write-Host "===== VEIO startup smoke report ====="
    foreach ($Line in $Report) { Write-Host $Line }
    Write-Host "===== end smoke report ====="
}

function Find-InPackage([string]$LeafName) {
    # Startup polling must stay cheap: the release contains thousands of skill
    # files, so never recurse through the whole package every 500 ms. VEIO writes
    # audit data beside main.py and early diagnostics under BASE_DIR/logs.
    $Candidates = @(
        (Join-Path $TempDirectory $LeafName),
        (Join-Path $TempDirectory "logs\$LeafName"),
        (Join-Path $TempDirectory "lok_data\$LeafName"),
        (Join-Path $TempDirectory "_internal\$LeafName"),
        (Join-Path $TempDirectory "_internal\logs\$LeafName"),
        (Join-Path $TempDirectory "_internal\lok_data\$LeafName")
    )
    foreach ($Candidate in $Candidates) {
        if (Test-Path -LiteralPath $Candidate -PathType Leaf) { return $Candidate }
    }
    return $null
}

function Clear-StaleStartupArtifacts {
    # The health marker must belong to this exact launch. Never let a copied
    # audit/diagnostic file from a previous run make the package pass early.
    foreach ($Name in @("audit_log.jsonl", "startup_diagnostics.log", "loky_errors.log")) {
        $Candidates = @(
            (Join-Path $TempDirectory $Name),
            (Join-Path $TempDirectory "logs\\$Name"),
            (Join-Path $TempDirectory "lok_data\\$Name"),
            (Join-Path $TempDirectory "_internal\\$Name"),
            (Join-Path $TempDirectory "_internal\\logs\\$Name"),
            (Join-Path $TempDirectory "_internal\\lok_data\\$Name")
        )
        foreach ($Candidate in $Candidates) {
            if (Test-Path -LiteralPath $Candidate -PathType Leaf) {
                Remove-Item -LiteralPath $Candidate -Force
            }
        }
    }
}

function Find-InPackageRecursive([string]$LeafName) {
    # One-shot fallback for diagnostics only, never used in the hot startup loop.
    $Found = Get-ChildItem -LiteralPath $TempDirectory -Recurse -Force -File `
        -Filter $LeafName -ErrorAction SilentlyContinue
    if (-not $Found) { return $null }
    return ($Found | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}

function Add-DiagnosticsToReport {
    # Real exception evidence: early excepthook diagnostics, application error
    # log and the audit trail - wherever they exist inside the isolated copy.
    if ($script:DiagnosticsPrinted) { return }
    $script:DiagnosticsPrinted = $true
    foreach ($Name in @("startup_diagnostics.log", "loky_errors.log", "audit_log.jsonl")) {
        $Found = Find-InPackage $Name
        if (-not $Found) { $Found = Find-InPackageRecursive $Name }
        if ($Found) {
            $Report.Add("--- $Name ($Found) ---")
            (Get-Content -LiteralPath $Found -Tail 80) | ForEach-Object { $Report.Add($_) }
        }
    }
}

try {
    $PackageDirectory = (Resolve-Path -LiteralPath $PackageDirectory).Path
    $ExecutablePath = Join-Path $PackageDirectory "VEIO.exe"
    if (-not (Test-Path -LiteralPath $ExecutablePath -PathType Leaf)) {
        throw "VEIO.exe was not found in package directory: $PackageDirectory"
    }

    # Run from an isolated copy so smoke-test state, .env and logs never enter the release ZIP.
    $TempDirectory = Join-Path ([System.IO.Path]::GetTempPath()) ("VEIO-smoke-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $TempDirectory -Force | Out-Null
    Get-ChildItem -LiteralPath $PackageDirectory -Force | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $TempDirectory -Recurse -Force
    }

    $TempExecutable = Join-Path $TempDirectory "VEIO.exe"
    if (-not (Test-Path -LiteralPath $TempExecutable -PathType Leaf)) {
        throw "VEIO.exe was not copied into the isolated smoke-test directory."
    }

    # The packaged application expects a local .env file. A blank template is sufficient
    # for startup validation and ensures no real API credentials are used in CI.
    $EnvFile = Join-Path $TempDirectory ".env"
    $EnvTemplate = Join-Path $TempDirectory ".env.example"
    if (-not (Test-Path -LiteralPath $EnvFile) -and (Test-Path -LiteralPath $EnvTemplate)) {
        Copy-Item -LiteralPath $EnvTemplate -Destination $EnvFile
    }

    $env:QT_QPA_PLATFORM = "offscreen"
    $env:QTWEBENGINE_DISABLE_SANDBOX = "1"
    $env:QTWEBENGINE_CHROMIUM_FLAGS = "--no-sandbox --disable-gpu"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONIOENCODING = "utf-8"

    $Report.Add("VEIO Windows startup smoke test")
    $Report.Add("Started: $([DateTime]::UtcNow.ToString('o'))")
    $Report.Add("Executable: $TempExecutable")
    $Report.Add("Timeout: $TimeoutSeconds seconds")

    Clear-StaleStartupArtifacts
    $PostMarkerStabilitySeconds = 3
    $Report.Add("Post-marker process stability: $PostMarkerStabilitySeconds seconds.")
    $Stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
    $Process = Start-Process -FilePath $TempExecutable -WorkingDirectory $TempDirectory -PassThru

    while ($Stopwatch.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
        Start-Sleep -Milliseconds 500
        $Process.Refresh()
        if ($Process.HasExited) {
            $ExitCode = $Process.ExitCode
            $Report.Add("FAIL: VEIO.exe exited during startup.")
            $Report.Add("Exit code: $ExitCode")
            Add-DiagnosticsToReport
            throw "VEIO.exe exited during the $TimeoutSeconds-second startup smoke test (exit code $ExitCode)."
        }

        # A windowed (console=False) unhandled exception shows a PyInstaller dialog and
        # keeps the process alive, so "still running" alone is not proof of a healthy start.
        $WindowTitle = $Process.MainWindowTitle
        if ($WindowTitle -match 'Unhandled exception|Traceback|Failed to execute script') {
            $Report.Add("FAIL: VEIO.exe raised an unhandled-exception dialog (window title: '$WindowTitle').")
            Add-DiagnosticsToReport
            throw "VEIO.exe raised an unhandled-exception dialog during startup (window title: '$WindowTitle')."
        }

        # Genuine startup-health criterion: the application must write a fresh
        # 'application_startup_complete' marker during this exact launch. Then it
        # must remain alive for a short stability window so a crash immediately
        # after app.exec() begins cannot be reported as a successful startup.
        if (-not $StartupMarkerObserved) {
            $AuditFile = Find-InPackage "audit_log.jsonl"
            if ($AuditFile -and (Select-String -LiteralPath $AuditFile -Pattern 'application_startup_complete' -Quiet)) {
                $StartupMarkerObserved = $true
                $StartupMarkerObservedAt = $Stopwatch.Elapsed.TotalSeconds
                $Report.Add("Fresh startup marker observed after $([math]::Round($StartupMarkerObservedAt, 1)) seconds.")
            }
        }
        if (
            $StartupMarkerObserved -and
            ($Stopwatch.Elapsed.TotalSeconds - $StartupMarkerObservedAt -ge $PostMarkerStabilitySeconds)
        ) {
            $StartupHealthy = $true
            $Report.Add("Process remained alive for $PostMarkerStabilitySeconds seconds after the startup marker.")
            break  # Healthy start proven after the stability window.
        }

        # Persisted early-startup diagnostics (main.py excepthook) - real exception
        # type, message and traceback without secrets.
        if (-not $DiagnosticsPrinted) {
            if (Find-InPackage "startup_diagnostics.log") {
                Add-DiagnosticsToReport
            }
        }
    }

    $Process.Refresh()
    if ($Process.HasExited) {
        throw "VEIO.exe exited before the startup smoke test completed."
    }

    if (-not $StartupHealthy) {
        $Report.Add("FAIL: VEIO.exe stayed alive but never completed required initialization (no 'application_startup_complete' marker found).")
        Add-DiagnosticsToReport
        throw "VEIO.exe did not reach a healthy startup state within $TimeoutSeconds seconds (missing application_startup_complete marker)."
    }

    $Stopwatch.Stop()
    $Report.Add("PASS: VEIO.exe reached a healthy startup state (startup marker found) in $([math]::Round($Stopwatch.Elapsed.TotalSeconds, 1)) seconds.")
    $Report.Add("Process ID: $($Process.Id)")
    $Report.Add("Result: PASS")
    Write-Host "VEIO startup smoke test passed: healthy startup reached in $([math]::Round($Stopwatch.Elapsed.TotalSeconds, 1)) seconds."
}
catch {
    $Report.Add("Result: FAIL")
    $Report.Add("Error: $($_.Exception.Message)")
    Save-SmokeReport
    Write-SmokeReportToLog
    throw
}
finally {
    if ($Process) {
        try {
            $Process.Refresh()
            if (-not $Process.HasExited) {
                Stop-Process -Id $Process.Id -Force -ErrorAction SilentlyContinue
                $null = $Process.WaitForExit(5000)
            }
        }
        catch {
            Write-Warning "Could not clean up smoke-test process $($Process.Id): $($_.Exception.Message)"
        }
    }

    if ($TempDirectory -and (Test-Path -LiteralPath $TempDirectory)) {
        # Retain startup diagnostics from the isolated directory before cleanup so
        # CI keeps real failure evidence (exception traces, audit log, error log).
        try {
            $DiagnosticsDirectory = Join-Path (Get-Location).Path "VEIO-smoke-diagnostics"
            New-Item -ItemType Directory -Path $DiagnosticsDirectory -Force | Out-Null
            foreach ($Name in @("startup_diagnostics.log", "loky_errors.log", "audit_log.jsonl")) {
                $Found = Find-InPackage $Name
                if (-not $Found) { $Found = Find-InPackageRecursive $Name }
                if ($Found) {
                    Copy-Item -LiteralPath $Found -Destination (Join-Path $DiagnosticsDirectory $Name) -Force
                    $Report.Add("Diagnostic retained: $Name")
                }
            }
        }
        catch {
            Write-Warning "Could not retain smoke-test diagnostics: $($_.Exception.Message)"
        }

        Remove-Item -LiteralPath $TempDirectory -Recurse -Force -ErrorAction SilentlyContinue
    }

    if ($Report.Count -gt 0) {
        if (-not ($Report | Where-Object { $_ -eq "Result: PASS" -or $_ -eq "Result: FAIL" })) {
            $Report.Add("Result: FAIL")
        }
        Save-SmokeReport
    }
}
