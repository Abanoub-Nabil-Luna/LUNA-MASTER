#Requires -Version 5.1
<#
.SYNOPSIS
    قياس أداء وقت التشغيل لعملية VEIO (المرحلة 7 — بند قياس RAM/CPU).
.DESCRIPTION
    يرصد عملية VEIO.exe لمدة محددة ويأخذ عينات دورية من: الذاكرة العاملة
    (RAM)، الذاكرة الخاصة، نسبة المعالج (CPU%)، عدد الخيوط والمقابض.
    يطبع تقريرًا ملخصًا (متوسط/أقصى/أدنى) ويكتب CSV اختياريًا.
    ملاحظة صادقة: FPS لا يُقاس من خارج العملية؛ افتح صفحة الأفاتار مع
    ?perf=1 لتظهر لوحة FPS الحقيقية من حلقة الرسم داخل الصفحة.
.EXAMPLE
    .\measure_performance.ps1 -DurationSeconds 60 -IntervalSeconds 2
    .\measure_performance.ps1 -ProcessName VEIO -CsvPath .\veio_perf.csv
#>
[CmdletBinding()]
param(
    [string]$ProcessName = "VEIO",
    [int]$DurationSeconds = 60,
    [int]$IntervalSeconds = 2,
    [string]$CsvPath = ""
)

$ErrorActionPreference = "Stop"

if ($IntervalSeconds -lt 1) { $IntervalSeconds = 1 }
if ($DurationSeconds -lt $IntervalSeconds) { $DurationSeconds = $IntervalSeconds }

$Report = [System.Collections.Generic.List[string]]::new()
$Report.Add("=== قياس أداء وقت التشغيل — LUNA/VEIO ===")
$Report.Add(("العملية: {0} · المدة: {1} ثانية · العينة كل: {2} ثانية" -f $ProcessName, $DurationSeconds, $IntervalSeconds))

$samples = [System.Collections.Generic.List[object]]::new()
$deadline = (Get-Date).AddSeconds($DurationSeconds)

while ((Get-Date) -lt $deadline) {
    $procs = @(Get-Process -Name $ProcessName -ErrorAction SilentlyContinue)
    if ($procs.Count -eq 0) {
        $Report.Add("لم تُوجد عملية بهذا الاسم. شغّل VEIO أولًا أو صحح -ProcessName.")
        $Report | ForEach-Object { Write-Host $_ }
        exit 1
    }

    $totalRamMB = 0.0
    $totalPrivateMB = 0.0
    $totalCpuSeconds = 0.0
    $threads = 0
    $handles = 0
    foreach ($p in $procs) {
        $totalRamMB += $p.WorkingSet64 / 1MB
        try { $totalPrivateMB += $p.PrivateMemorySize64 / 1MB } catch {}
        try { $totalCpuSeconds += $p.TotalProcessorTime.TotalSeconds } catch {}
        $threads += $p.Threads.Count
        $handles += $p.HandleCount
    }
    $samples.Add([pscustomobject]@{
        Time      = (Get-Date).ToString("HH:mm:ss")
        RamMB     = [math]::Round($totalRamMB, 1)
        PrivateMB = [math]::Round($totalPrivateMB, 1)
        Threads   = $threads
        Handles   = $handles
        CpuSecondsTotal = [math]::Round($totalCpuSeconds, 3)
    })
    Start-Sleep -Seconds $IntervalSeconds
}

# CPU% = دلتا وقت المعالج الإجمالي / (المدة × عدد الأنوية المنطقية)
$cpuPercent = $null
if ($samples.Count -ge 2) {
    $cpuDelta = $samples[$samples.Count - 1].CpuSecondsTotal - $samples[0].CpuSecondsTotal
    $elapsed = ($samples.Count - 1) * $IntervalSeconds
    $logicalCores = [Environment]::ProcessorCount
    if ($elapsed -gt 0 -and $logicalCores -gt 0) {
        $cpuPercent = [math]::Round(100 * $cpuDelta / ($elapsed * $logicalCores), 1)
    }
}

$rams = $samples | ForEach-Object { $_.RamMB }
$privateMemory = $samples | ForEach-Object { $_.PrivateMB }
$Report.Add("")
$Report.Add(("عدد العينات: {0}" -f $samples.Count))
$Report.Add(("RAM (MB): متوسط {0} · أقصى {1} · أدنى {2}" -f `
    ([math]::Round(($rams | Measure-Object -Average).Average, 1)), `
    ([math]::Round(($rams | Measure-Object -Maximum).Maximum, 1)), `
    ([math]::Round(($rams | Measure-Object -Minimum).Minimum, 1))))
$Report.Add(("Private memory (MB): متوسط {0} · أقصى {1} · أدنى {2}" -f `
    ([math]::Round(($privateMemory | Measure-Object -Average).Average, 1)), `
    ([math]::Round(($privateMemory | Measure-Object -Maximum).Maximum, 1)), `
    ([math]::Round(($privateMemory | Measure-Object -Minimum).Minimum, 1))))
if ($null -ne $cpuPercent) {
    $Report.Add(("CPU المتوسط خلال المدة: {0}% من {1} نواة منطقية" -f $cpuPercent, [Environment]::ProcessorCount))
}
$Report.Add(("الخيوط: {0} · المقابض: {1} (آخر عينة)" -f $samples[$samples.Count - 1].Threads, $samples[$samples.Count - 1].Handles))
$Report.Add("FPS: افتح صفحة الأفاتار مع ?perf=1 — اللوحة تعرض FPS حلقة الرسم الحقيقية.")

if ($CsvPath) {
    $samples | Export-Csv -Path $CsvPath -NoTypeInformation -Encoding UTF8
    $Report.Add(("كُتبت العينات الخام إلى: {0}" -f (Resolve-Path $CsvPath -ErrorAction SilentlyContinue)))
}

$Report | ForEach-Object { Write-Host $_ }
exit 0
