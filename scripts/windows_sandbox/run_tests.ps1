# مشغّل الاختبارات داخل Windows Sandbox — نظام #1 (يتشغل داخل الحاوية فقط).
# دورة patch→build→test في بيئة واحدة معزولة: بيئة افتراضية نظيفة داخل مجلد
# النتائج المعيّن + تبعيات المستودع + pytest بدون واجهة رسومية، ثم توثيق كود
# الخروج في مجلد النتائج على المضيف فيبقى بعد تدمير الـSandbox بكل ما بداخله.
param(
    [Parameter(Mandatory = $true)][string]$RepoInSandbox,
    [Parameter(Mandatory = $true)][string]$ResultsInSandbox
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $RepoInSandbox

$resultsDir = Join-Path $ResultsInSandbox 'sandbox-results'
New-Item -ItemType Directory -Force -Path $resultsDir | Out-Null
$log = Join-Path $resultsDir 'pytest-output.txt'
"=== LUNA sandbox test run $(Get-Date -Format o) ===" | Out-File -FilePath $log -Encoding utf8

# 1) build: بيئة افتراضية نظيفة كل تشغيل (الـSandbox يعيد الضبط ذاتيًا عند الإقلاع)
$venvDir = Join-Path $ResultsInSandbox '.sandbox-venv'
python -m venv $venvDir 2>&1 | Tee-Object -FilePath $log -Append
$venvPython = Join-Path $venvDir 'Scripts\python.exe'
& $venvPython -m pip install --upgrade pip 2>&1 | Tee-Object -FilePath $log -Append
& $venvPython -m pip install -r requirements.txt 2>&1 | Tee-Object -FilePath $log -Append
if (Test-Path 'requirements-optional.txt') {
    & $venvPython -m pip install -r requirements-optional.txt 2>&1 | Tee-Object -FilePath $log -Append
}

# 2) test: بلا واجهة رسومية داخل الحاوية
$env:QT_QPA_PLATFORM = 'offscreen'
& $venvPython -m pytest tests -v --tb=short 2>&1 | Tee-Object -FilePath $log -Append
$code = $LASTEXITCODE

# 3) توثيق النتيجة على المضيف ثم الخروج بنفس كود pytest
Set-Content -Path (Join-Path $resultsDir 'exit-code.txt') -Value $code -Encoding ascii
Write-Host ('SANDBOX_TEST_EXIT_CODE=' + $code)
exit $code
