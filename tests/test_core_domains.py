# -*- coding: utf-8 -*-
"""حارس تنظيم modules/core إلى مجالات (المرحلة 3، دفعة 6 — بند 1.2).

يغطي: اكتمال خريطة المجالات (لا ملف بلا مجال)، تطابق مجال memory الفعلي
مع الخريطة، سلامة طبقة التوافق (الاستيراد المسطّح = وحدة التنفيذ نفسها
بلا ازدواج حالة)، وعدم رجوع وحدات التنفيذ إلى مسارات قديمة.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'modules' / 'core'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CORE))

from tools.core_domain_map import classify, external_import_counts  # noqa: E402

MEMORY_MODULES = (
    'loky_archive_index', 'loky_context', 'loky_correction_learning',
    'loky_daily_memory', 'loky_data_control', 'loky_decision_journal',
    'loky_dialog_memory', 'loky_dialogue_context', 'loky_embeddings',
    'loky_experience_reasoning', 'loky_memory_factory', 'loky_memory_graphiti',
    'loky_memory_mem0', 'loky_memory_plus', 'loky_vector_memory',
    'luna_retention',
)


def test_every_core_module_is_classified():
    names = sorted(p.stem for p in CORE.glob('*.py'))
    for name in names:
        assert classify(name) != 'unclassified', f'{name} needs a domain rule or override'


def test_memory_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'memory').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(MEMORY_MODULES)
    for name in MEMORY_MODULES:
        assert classify(name) == 'memory', f'{name} classified outside memory'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_memory_shims_reexport_impl_with_identity():
    for name in MEMORY_MODULES:
        flat = __import__(name)
        impl = __import__(f'memory.{name}', fromlist=['x'])
        public = [n for n in dir(impl) if not n.startswith('_')]
        assert public, f'{name} impl exposes nothing?'
        for attr in public:
            assert getattr(flat, attr) is getattr(impl, attr), \
                f'{name}.{attr} identity differs between flat shim and impl'


def test_memory_impl_files_were_moved_verbatim():
    for name in MEMORY_MODULES:
        impl = (CORE / 'memory' / f'{name}.py').read_text(encoding='utf-8')
        assert '__file__' not in impl, \
            f'{name} uses __file__ — path depth changed after move, needs documented adaptation'
        assert 'طبقة توافق' not in impl, f'{name} impl must not be a shim'


def test_domain_map_doc_is_fresh():
    out = subprocess.run([sys.executable, str(ROOT / 'tools' / 'core_domain_map.py'),
                          '--check'], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_no_new_top_level_directory_collisions():
    for p in CORE.iterdir():
        if p.is_dir() and p.name not in ('__pycache__', 'memory'):
            raise AssertionError(
                f'untracked core subpackage {p.name}/ — add it to the domain map flow first')
