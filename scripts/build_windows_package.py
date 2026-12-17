# -*- coding: utf-8 -*-
"""build_windows_package.py — بناء حزمة ويندوز لـ VEIO عبر PyInstaller.

الاستخدام: python -X utf8 scripts/build_windows_package.py
الناتج: dist/VEIO/VEIO.exe (+ مجلد التشغيل)
ملاحظات: يستثني الحزم العلمية الثقيلة غير المستخدمة، ويحافظ على
بيانات التشغيل المطلوبة (assets/LOK) داخل مجلد التوزيع بنسخها بعد البناء.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXCLUDES = [
    '--exclude-module', 'torch',
    '--exclude-module', 'tensorflow',
    '--exclude-module', 'matplotlib',
    '--exclude-module', 'IPython',
    '--exclude-module', 'jupyter',
    '--exclude-module', 'notebook',
    '--exclude-module', 'tkinter',
]

def main() -> int:
    spec_done = (ROOT / 'build').exists()
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
           '--windowed', '--name', 'VEIO'] + EXCLUDES + ['main.py']
    print('BUILD_CMD', ' '.join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=str(ROOT))
    if r.returncode != 0:
        print('BUILD_FAILED', r.returncode)
        return r.returncode
    dist = ROOT / 'dist' / 'VEIO'
    # نسخ بيانات التشغيل إن وُجدت (اختيارية عند الغياب)
    for data in ('assets', 'LOK'):
        src = ROOT / data
        if src.is_dir():
            dst = dist / data
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            print('COPIED_DATA', data, flush=True)
    exe = dist / 'VEIO.exe'
    print('EXE_SIZE_MB', round(exe.stat().st_size / (1024 * 1024), 1) if exe.exists() else 'MISSING', flush=True)
    total = sum(f.stat().st_size for f in dist.rglob('*') if f.is_file())
    print('DIST_TOTAL_MB', round(total / (1024 * 1024), 1), flush=True)
    print('BUILD_OK', flush=True)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
