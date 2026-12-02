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
    }

    $Process.Refresh()
    if ($Process.HasExited) {
        throw "LUNA.exe exited before the startup smoke test completed."
    }

    $Stopwatch.Stop()
    $Report.Add("PASS: LUNA.exe remained running for $([math]::Round($Stopwatch.Elapsed.TotalSeconds, 1)) seconds.")
    $Report.Add("Process ID: $($Process.Id)")
    $Report.Add("Result: PASS")
    Write-Host "LUNA startup smoke test passed. Process remained alive for $([math]::Round($Stopwatch.Elapsed.TotalSeconds, 1)) seconds."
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
        Remove-Item -LiteralPath $TempDirectory -Recurse -Force -ErrorAction SilentlyContinue
    }

    if ($Report.Count -gt 0) {
        if (-not ($Report | Where-Object { $_ -eq "Result: PASS" -or $_ -eq "Result: FAIL" })) {
            $Report.Add("Result: FAIL")
        }
        Save-SmokeReport
    }
}
