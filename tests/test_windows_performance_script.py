"""Static contract tests for the Windows performance measurement helper."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_performance_helper_measures_working_and_private_memory():
    script = (ROOT / "packaging" / "windows" / "measure_performance.ps1").read_text(
        encoding="utf-8"
    )

    assert "$p.WorkingSet64 / 1MB" in script
    assert "$p.PrivateMemorySize64 / 1MB" in script
    assert "PrivateMB = [math]::Round($totalPrivateMB, 1)" in script
    assert "$privateMemory = $samples | ForEach-Object { $_.PrivateMB }" in script
    assert "Private memory (MB)" in script


def test_private_memory_is_included_in_exported_sample_rows():
    script = (ROOT / "packaging" / "windows" / "measure_performance.ps1").read_text(
        encoding="utf-8"
    )

    sample_block = script.split("$samples.Add([pscustomobject]@{", 1)[1].split("})", 1)[0]
    export_block = script.split('if ($CsvPath)', 1)[1]
    assert "PrivateMB" in sample_block
    assert "$samples | Export-Csv" in export_block
