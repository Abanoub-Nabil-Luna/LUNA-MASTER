#Requires -Version 5.1
<#
.SYNOPSIS
    فحص متطلبات الجهاز لتشغيل LUNA على Windows.
.DESCRIPTION
    يتحقق من الحد الأدنى: Windows 10 أو أحدث، ذاكرة 4 GB، مساحة فارغة 2 GB.
    يعيد رمز خروج 0 عند نجاح كل الفحوص، و1 عند فشل أي حد أدنى، ويعرض تقريرًا نصيًا.
#>
[CmdletBinding()]
param(
    [int]$MinRamGB = 4,
    [int]$MinFreeDiskGB = 2
)

$ErrorActionPreference = "Stop"
$Report = [System.Collections.Generic.List[string]]::new()
$Failed = $false

$Report.Add("=== فحص متطلبات الجهاز — LUNA MASTER ===")

$os = Get-CimInstance -ClassName Win32_OperatingSystem
$osVersion = [Version]$os.Version
$Report.Add(("نظام التشغيل: {0} (إصدار {1})" -f $os.Caption, $os.Version))
if ($osVersion.Major -lt 10) {
    $Report.Add("فشل: يتطلب Windows 10 أو أحدث.")
    $Failed = $true
} else {
    $Report.Add("ناجح: نظام التشغيل مدعوم.")
}

$totalRamGB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2)
$Report.Add(("الذاكرة: {0} GB (الحد الأدنى {1} GB)" -f $totalRamGB, $MinRamGB))
if ($totalRamGB -lt $MinRamGB) {
    $Report.Add("فشل: الذاكرة أقل من الحد الأدنى.")
    $Failed = $true
} else {
    $Report.Add("ناجح: الذاكرة كافية.")
}

$drive = Get-PSDrive -Name $PWD.Drive.Name
$freeGB = [math]::Round($drive.Free / 1GB, 2)
$Report.Add(("المساحة الحرة على القرص {0}: {1} GB (الحد الأدنى {2} GB)" -f $drive.Name, $freeGB, $MinFreeDiskGB))
if ($freeGB -lt $MinFreeDiskGB) {
    $Report.Add("فشل: المساحة الحرة أقل من الحد الأدنى.")
    $Failed = $true
} else {
    $Report.Add("ناجح: المساحة كافية.")
}

if ($Failed) {
    $Report.Add("النتيجة: الجهاز لا يستوفي الحد الأدنى للتشغيل.")
} else {
    $Report.Add("النتيجة: الجهاز مستوفٍ للمتطلبات. ملاحظة: OCR وبعض وظائف الوسائط قد تحتاج برامج خارجية (Tesseract/FFmpeg).")
}

$Report | ForEach-Object { Write-Host $_ }
$Report | Set-Content -LiteralPath (Join-Path (Get-Location).Path "LUNA-device-check.txt") -Encoding UTF8
if ($Failed) { exit 1 } else { exit 0 }
