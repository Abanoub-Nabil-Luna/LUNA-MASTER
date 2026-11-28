import zipfile
from datetime import datetime
from pathlib import Path

from lok_capabilities import BackupManager


def test_daily_backup_is_idempotent_and_excludes_env(tmp_path):
    (tmp_path / 'main.py').write_text('print("safe")', encoding='utf-8')
    (tmp_path / '.env').write_text('OPENAI_API_KEY=do-not-ship', encoding='utf-8')
    manager = BackupManager(tmp_path)
    first = manager.create_daily_backup(retention_days=10)
    second = manager.create_daily_backup(retention_days=10)
    assert first == second and first.is_file()
    with zipfile.ZipFile(first) as archive:
        names = archive.namelist()
        assert 'main.py' in names
        assert '.env' not in names
        assert not any(name.endswith('.env') for name in names)


def test_daily_backup_prunes_old_daily_archives_only(tmp_path):
    manager = BackupManager(tmp_path)
    manager.backup_dir.mkdir(parents=True)
    old = []
    for index in range(12):
        path = manager.backup_dir / f'LOK_backup_202601{index+1:02d}_000000_daily.zip'
        path.write_bytes(b'old')
        old.append(path)
    manual = manager.backup_dir / 'LOK_backup_manual.zip'
    manual.write_bytes(b'manual')
    latest = manager.create_daily_backup(retention_days=10)
    daily = list(manager.backup_dir.glob('LOK_backup_*_daily.zip'))
    assert latest.is_file()
    assert len(daily) == 10
    assert manual.is_file()
