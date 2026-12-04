[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PackageDirectory,

    [ValidateRange(10, 120)]
    [int]$TimeoutSeconds = 30
)

$ErrorActionPreference = "Stop"
$ReportPath = Join-Path (Get-Location).Path "LUNA-startup-smoke.txt"
$Report = [System.Collections.Generic.List[string]]::new()
$TempDirectory = $null
$Process = $null
$StartupHealthy = $false

function Save-SmokeReport {
    $Report | Set-Content -LiteralPath $ReportPath -Encoding UTF8
}

try {
    $PackageDirectory = (Resolve-Path -LiteralPath $PackageDirectory).Path
    $ExecutablePath = Join-Path $PackageDirectory "LUNA.exe"
    if (-not (Test-Path -LiteralPath $ExecutablePath -PathType Leaf)) {
        throw "LUNA.exe was not found in package directory: $PackageDirectory"
    }

    # Run from an isolated copy so smoke-test state, .env and logs never enter the release ZIP.
    $TempDirectory = Join-Path ([System.IO.Path]::GetTempPath()) ("LUNA-smoke-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $TempDirectory -Force | Out-Null
    Get-ChildItem -LiteralPath $PackageDirectory -Force | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $TempDirectory -Recurse -Force
    }

    $TempExecutable = Join-Path $TempDirectory "LUNA.exe"
    if (-not (Test-Path -LiteralPath $TempExecutable -PathType Leaf)) {
        throw "LUNA.exe was not copied into the isolated smoke-test directory."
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

    $Report.Add("LUNA Windows startup smoke test")
    $Report.Add("Started: $([DateTime]::UtcNow.ToString('o'))")
    $Report.Add("Executable: $TempExecutable")
    $Report.Add("Timeout: $TimeoutSeconds seconds")

    $Stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
    $Process = Start-Process -FilePath $TempExecutable -WorkingDirectory $TempDirectory -PassThru

    while ($Stopwatch.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
        Start-Sleep -Milliseconds 500
        $Process.Refresh()
        if ($Process.HasExited) {
            $ExitCode = $Process.ExitCode
            $Report.Add("FAIL: LUNA.exe exited during startup.")
            $Report.Add("Exit code: $ExitCode")
            $ErrorLog = Join-Path $TempDirectory "logs/loky_errors.log"
            if (Test-Path -LiteralPath $ErrorLog) {
                $Report.Add("Application error log:")
                (Get-Content -LiteralPath $ErrorLog -Tail 80) | ForEach-Object { $Report.Add($_) }
            }
            throw "LUNA.exe exited during the $TimeoutSeconds-second startup smoke test (exit code $ExitCode)."
        }

        # A windowed (console=False) unhandled exception shows a PyInstaller dialog and
        # keeps the process alive, so "still running" alone is not proof of a healthy start.
        $WindowTitle = $Process.MainWindowTitle
        if ($WindowTitle -match 'Unhandled exception|Traceback|Failed to execute script') {
            $Report.Add("FAIL: LUNA.exe raised an unhandled-exception dialog (window title: '$WindowTitle').")
            $ErrorLog = Join-Path $TempDirectory "logs/loky_errors.log"
            if (Test-Path -LiteralPath $ErrorLog) {
                $Report.Add("Application error log:")
                (Get-Content -LiteralPath $ErrorLog -Tail 80) | ForEach-Object { $Report.Add($_) }
            }
            throw "LUNA.exe raised an unhandled-exception dialog during startup (window title: '$WindowTitle')."
        }

        # Genuine startup-health criterion: the application must write its
        # 'application_startup_complete' audit marker (main.py, after the window is
        # shown and the system prompt is built) into the isolated directory.
        # Staying alive alone is NOT a healthy start.
        $AuditLog = Join-Path $TempDirectory "audit_log.jsonl"
        if (-not $StartupHealthy -and (Test-Path -LiteralPath $AuditLog)) {
            if (Select-String -LiteralPath $AuditLog -Pattern 'application_startup_complete' -Quiet) {
                $StartupHealthy = $true
                $Report.Add("Startup marker found after $([math]::Round($Stopwatch.Elapsed.TotalSeconds, 1)) seconds.")
            }
        }

        # Persisted early-startup diagnostics (main.py excepthook) - real exception
        # type, message and traceback without secrets.
        $StartupDiagnostics = Join-Path $TempDirectory "logs/startup_diagnostics.log"
        if (Test-Path -LiteralPath $StartupDiagnostics) {
            $Report.Add("Startup diagnostics present (see retained LUNA-smoke-diagnostics/startup_diagnostics.log):")
            (Get-Content -LiteralPath $StartupDiagnostics -Tail 60) | ForEach-Object { $Report.Add($_) }
        }
    }

    $Process.Refresh()
    if ($Process.HasExited) {
        throw "LUNA.exe exited before the startup smoke test completed."
    }

    if (-not $StartupHealthy) {
        $Report.Add("FAIL: LUNA.exe stayed alive but never completed required initialization (no 'application_startup_complete' marker in audit_log.jsonl).")
        throw "LUNA.exe did not reach a healthy startup state within $TimeoutSeconds seconds (missing application_startup_complete marker)."
    }

    $Stopwatch.Stop()
    $Report.Add("PASS: LUNA.exe reached a healthy startup state (startup marker found) in $([math]::Round($Stopwatch.Elapsed.TotalSeconds, 1)) seconds.")
    $Report.Add("Process ID: $($Process.Id)")
    $Report.Add("Result: PASS")
    Write-Host "LUNA startup smoke test passed: healthy startup reached in $([math]::Round($Stopwatch.Elapsed.TotalSeconds, 1)) seconds."
}
catch {
    $Report.Add("Result: FAIL")
    $Report.Add("Error: $($_.Exception.Message)")
    Save-SmokeReport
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
            $DiagnosticsDirectory = Join-Path (Get-Location).Path "LUNA-smoke-diagnostics"
            New-Item -ItemType Directory -Path $DiagnosticsDirectory -Force | Out-Null
            foreach ($DiagnosticFile in @(
                (Join-Path $TempDirectory "startup_diagnostics.log"),
                (Join-Path $TempDirectory "audit_log.jsonl"),
                (Join-Path $TempDirectory "logs/loky_errors.log")
            )) {
                if (Test-Path -LiteralPath $DiagnosticFile) {
                    $DestinationName = Split-Path $DiagnosticFile -Leaf
                    Copy-Item -LiteralPath $DiagnosticFile -Destination (Join-Path $DiagnosticsDirectory $DestinationName) -Force
                    $Report.Add("Diagnostic retained: $DestinationName")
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
