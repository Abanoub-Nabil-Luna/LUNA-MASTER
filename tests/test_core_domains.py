# -*- coding: utf-8 -*-
"""حارس تنظيم modules/core إلى مجالات (المرحلة 3، دفعة 6 — بند 1.2).

يغطي: اكتمال خريطة المجالات (لا ملف بلا مجال)، تطابق مجال memory الفعلي
مع الخريطة، سلامة طبقة التوافق (الاستيراد المسطّح = وحدة التنفيذ نفسها
بلا ازدواج حالة)، وعدم رجوع وحدات التنفيذ إلى مسارات قديمة.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'modules' / 'core'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CORE))

from tools.core_domain_map import classify, _physical_moved_counts  # noqa: E402

MEMORY_MODULES = (
    'loky_archive_index', 'loky_context', 'loky_correction_learning',
    'loky_daily_memory', 'loky_data_control', 'loky_decision_journal',
    'loky_dialog_memory', 'loky_dialogue_context', 'loky_embeddings',
    'loky_experience_reasoning', 'loky_memory_factory', 'loky_memory_graphiti',
    'loky_memory_mem0', 'loky_memory_plus', 'loky_vector_memory',
    'luna_retention',
)

AGENTS_MODULES = (
    'agent_task_lifecycle', 'loky_agents', 'loky_automation_planner',
    'computer_control', 'loky_agent_loop', 'loky_browser_agent',
    'loky_browser_use', 'loky_cognition', 'loky_compound_commands',
    'loky_computer_agent', 'loky_confidence_meter', 'loky_control_sessions',
    'loky_emotional_intelligence', 'loky_friend', 'loky_gradual_autonomy',
    'loky_parallel_agents', 'loky_parallel_solutions', 'loky_pc_remote',
    'loky_temporal_perception', 'loky_windows_native', 'loky_windows_uia',
    'loky_work_sessions', 'luna_agent_teams', 'luna_browser_sessions',
    'loky_browser_extract', 'veio_windows_tree',
    'luna_subagents', 'luna_windows_sandbox',
)

PROVIDERS_MODULES = (
    'lok_model_router', 'lok_web', 'loky_deepeval', 'loky_eval',
    'loky_eval_deepeval', 'loky_litellm_backend', 'loky_mode_router',
    'loky_providers', 'loky_v5_auto_router', 'provider_registry',
)

QUALITY_MODULES = (
    'loky_hidden_dependencies',
    'loky_hypothesis_lab',
    'loky_knowledge_gap_detector',
    'loky_regression_detector',
    'loky_task_checkpoints',
    'loky_task_evidence',
    'luna_accuracy',
    'luna_forecasting',
)

FEATURES_MODULES = (
    'loky_group1', 'loky_group2', 'loky_group3', 'loky_group4',
    'loky_group5', 'loky_group6', 'loky_group7', 'loky_group8',
    'loky_group9', 'loky_group10', 'loky_group11', 'loky_group12',
    'loky_group13', 'loky_extras', 'loky_extra_hub', 'loky_hub',
    'loky_unified', 'loky_unified_architecture', 'loky_skills',
    'loky_skill_creator', 'loky_skill_security', 'loky_skills_assessment',
    'loky_document_tools', 'loky_document_diff', 'loky_auto_documentation', 'loky_briefing',
    'loky_capability_benchmark', 'loky_evolution_map',
    'loky_experiment_branches', 'loky_finetuning', 'loky_hybrid_runtime',
    'loky_patch', 'loky_project_map', 'loky_project_portfolio',
    'loky_qwencleo', 'loky_user_experiment_log', 'veio_durable_runner',
    'veio_proactive_v2', 'veio_project_workspace', 'veio_task_board',
    'veio_artifact_workspace', 'loky_decision_simulator',
    'veio_avatar_bridge', 'veio_control_lock', 'veio_conversation_intelligence',
    'veio_model_capabilities', 'veio_project_activation', 'veio_team_planner',
    'loky_creative_intelligence', 'loky_finance_vault', 'loky_life_os',
    'loky_personal_coach', 'loky_time_intelligence',
)

# NOTE: the physical package is core_foundation/ (not foundation/) on purpose:
# modules/foundation/ is a real pre-existing package (secrets, permissions, ...)
# and a same-named subpackage would shadow it once modules/core is on sys.path.
FOUNDATION_MODULES = (
    'lok_assistant_profiles',
    'lok_automations',
    'lok_capabilities',
    'lok_core',
    'lok_feature_catalog',
    'lok_partial_features',
    'loky_error_log',
    'loky_focus_mode',
    'loky_foundation',
    'loky_notification_center',
    'loky_notify',
    'loky_release_manager',
    'loky_system_registry',
    'loky_v5_capabilities',
    'luna_capability_runtime',
    'luna_system_diagnostics',
    'veio_background_jobs',
    'veio_session_event_store',
    'veio_tool_registry',
)

INTEGRATIONS_MODULES = (
    'app_credentials', 'loky_extensions', 'loky_file_relations', 'loky_link',
    'loky_office_com', 'loky_office_package', 'loky_plugin_runtime',
    'loky_plugin_signatures', 'luna_data_analysis', 'luna_docling',
    'luna_duckdb_analysis', 'luna_file_search', 'luna_google_calendar',
    'luna_integrations', 'luna_oauth', 'veio_link_transport',
)

SAFETY_MODULES = (
    'loky_audio_gate', 'loky_chat_audit', 'loky_forensics_lab',
    'loky_resource_budgets', 'loky_safety_net', 'loky_source_rights',
    'loky_thermal_guard', 'luna_gate', 'veio_approval_inbox',
    'veio_command_risk',
)

UI_SUPPORT_MODULES = (
    'lok_avatars', 'lok_brand', 'loky_persona', 'loky_social_engine',
    'luna_avatar_behavior', 'luna_avatar_companion', 'luna_avatar_director',
    'luna_avatar_gaze', 'luna_avatar_host', 'luna_avatar_identity',
    'luna_avatar_interaction_contract', 'luna_avatar_look',
    'luna_avatar_performance',
    'luna_avatar_presentation', 'luna_control_room_layout',
    'luna_holographic_control_room', 'luna_persona_profile',
    'luna_personality_engine', 'luna_vrm_renderer',
)

# وحدات أصلية أُضيفت مباشرة إلى مجالاتها بعد نقل الوحدات القديمة.
# لا تحتاج shims مسطّحة لأنها لم تكن أسماء وحدات قديمة خارج المجلد.
AGENTS_DOMAIN_MODULES = AGENTS_MODULES + (
    'computer_control_facade', 'luna_multi_provider_team', 'luna_team_runtime',
)
PROVIDERS_DOMAIN_MODULES = PROVIDERS_MODULES + ('model_capabilities',)
UI_SUPPORT_DOMAIN_MODULES = UI_SUPPORT_MODULES + ('lipsync_chain_verification',)

# NOTE: the physical packages are core_vision/ and core_voice/ (not vision/,
# voice/) on purpose: modules/vision/ and modules/voice/ are real pre-existing
# packages, and a same-named subpackage would shadow them once modules/core is
# on sys.path (same reason as core_foundation/ above).
VISION_MODULES = (
    'lok_visual_avatar',
    'luna_avatar_display',
)

VOICE_MODULES = (
    'lok_wake_word', 'loky_sherpa_vad', 'loky_speech', 'loky_turn_detection',
    'loky_voice_services', 'luna_emotion_prosody', 'luna_voice_profiles',
)

MOVED_DOMAINS = {
    'memory': (CORE / 'memory', MEMORY_MODULES, 'دفعة 6-7'),
    'agents': (CORE / 'agents', AGENTS_MODULES, 'دفعة 8-15'),
    'providers': (CORE / 'providers', PROVIDERS_MODULES, 'دفعة 16-18'),
    'quality': (CORE / 'quality', QUALITY_MODULES, 'دفعة 19-20'),
    'core_foundation': (CORE / 'core_foundation', FOUNDATION_MODULES, 'دفعة 21-22'),
    'features': (CORE / 'features', FEATURES_MODULES, 'دفعة 23'),
    'integrations': (CORE / 'integrations', INTEGRATIONS_MODULES, 'دفعة 23'),
    'safety': (CORE / 'safety', SAFETY_MODULES, 'دفعة 23'),
    'ui_support': (CORE / 'ui_support', UI_SUPPORT_MODULES, 'دفعة 23'),
    'core_vision': (CORE / 'core_vision', VISION_MODULES, 'دفعة 23'),
    'core_voice': (CORE / 'core_voice', VOICE_MODULES, 'دفعة 23'),
}


def test_every_core_module_is_classified():
    names = sorted(p.stem for p in CORE.glob('*.py'))
    for name in names:
        assert classify(name) != 'unclassified', f'{name} needs a domain rule or override'


def test_main_uses_resolvable_package_imports_for_native_agent_modules():
    main_source = (ROOT / 'main.py').read_text(encoding='utf-8')
    native_modules = (
        'agents.luna_team_runtime',
        'agents.luna_multi_provider_team',
        'agents.computer_control_facade',
    )
    for module_name in native_modules:
        spec = importlib.util.find_spec(module_name)
        assert spec is not None and spec.origin, f'{module_name} is not importable from modules/core'
        expected = CORE / 'agents' / (module_name.rsplit('.', 1)[1] + '.py')
        assert Path(spec.origin).resolve() == expected.resolve()
        assert f'from {module_name} import' in main_source, f'main.py must use {module_name}'


def test_memory_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'memory').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(MEMORY_MODULES)
    for name in MEMORY_MODULES:
        assert classify(name) == 'memory', f'{name} classified outside memory'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_agents_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'agents').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(AGENTS_DOMAIN_MODULES)
    for name in AGENTS_DOMAIN_MODULES:
        assert classify(name) == 'agents', f'{name} classified outside agents'
    for name in AGENTS_MODULES:
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_providers_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'providers').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(PROVIDERS_DOMAIN_MODULES)
    for name in PROVIDERS_DOMAIN_MODULES:
        assert classify(name) == 'providers', f'{name} classified outside providers'
    for name in PROVIDERS_MODULES:
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_quality_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'quality').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(QUALITY_MODULES)
    for name in QUALITY_MODULES:
        assert classify(name) == 'quality', f'{name} classified outside quality'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_foundation_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'core_foundation').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(FOUNDATION_MODULES)
    for name in FOUNDATION_MODULES:
        assert classify(name) == 'foundation', f'{name} classified outside foundation'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_features_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'features').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(FEATURES_MODULES)
    for name in FEATURES_MODULES:
        assert classify(name) == 'features', f'{name} classified outside features'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_integrations_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'integrations').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(INTEGRATIONS_MODULES)
    for name in INTEGRATIONS_MODULES:
        assert classify(name) == 'integrations', f'{name} classified outside integrations'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_safety_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'safety').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(SAFETY_MODULES)
    for name in SAFETY_MODULES:
        assert classify(name) == 'safety', f'{name} classified outside safety'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_ui_support_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'ui_support').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(UI_SUPPORT_DOMAIN_MODULES)
    for name in UI_SUPPORT_DOMAIN_MODULES:
        assert classify(name) == 'ui_support', f'{name} classified outside ui_support'
    for name in UI_SUPPORT_MODULES:
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_vision_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'core_vision').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(VISION_MODULES)
    for name in VISION_MODULES:
        assert classify(name) == 'vision', f'{name} classified outside vision'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_voice_domain_matches_physical_layout():
    physical = sorted(p.stem for p in (CORE / 'core_voice').glob('*.py')
                      if p.name != '__init__.py')
    assert physical == sorted(VOICE_MODULES)
    for name in VOICE_MODULES:
        assert classify(name) == 'voice', f'{name} classified outside voice'
        shim = CORE / f'{name}.py'
        assert shim.exists(), f'compat shim missing for {name}'


def test_domain_shims_reexport_impl_with_identity():
    env_skipped = []
    for domain, (_, modules, _) in MOVED_DOMAINS.items():
        for name in modules:
            try:
                flat = __import__(name)
                impl = __import__(f'{domain}.{name}', fromlist=['x'])
            except ImportError as error:
                missing = getattr(error, 'name', '') or ''
                message = str(error)
                if missing.split('.')[0] in ENV_UNAVAILABLE_DEPS or any(
                        dep in message for dep in ENV_UNAVAILABLE_DEPS):
                    env_skipped.append(f'{domain}/{name}: {missing or "ImportError"}')
                    continue
                if _is_known_qt_graphics_import_error(domain, name, error):
                    env_skipped.append(f'{domain}/{name}: known Qt graphics dependency')
                    continue
                raise
            public = [n for n in dir(impl) if not n.startswith('_')]
            assert public, f'{domain}.{name} impl exposes nothing?'
            for attr in public:
                assert getattr(flat, attr) is getattr(impl, attr), \
                    f'{domain}.{name}.{attr} identity differs between flat shim and impl'
    assert all(
        s.split(': ', 1)[-1].split('.')[0] in ENV_UNAVAILABLE_DEPS
        or s.endswith(': known Qt graphics dependency')
        for s in env_skipped
    ), env_skipped


__FILE___ADAPTATIONS = {
    # luna_subagents: PROJECT_ROOT was parents[2] from modules/core/; after the
    # move to modules/core/agents/ it is parents[3]. The guard below requires
    # the adapted depth to be present so the exception cannot silently rot.
    'agents/luna_subagents': 'Path(__file__).resolve().parents[3]',
    # luna_agent_teams: PROJECT_ROOT was parents[2] from modules/core/; after
    # the move to modules/core/agents/ it is parents[3]. Same adaptation and
    # same guard rationale as luna_subagents above.
    'agents/luna_agent_teams': 'Path(__file__).resolve().parents[3]',
    # luna_capability_runtime: PROJECT_ROOT was parents[2] from modules/core/;
    # after the move to modules/core/core_foundation/ it is parents[3].
    'core_foundation/luna_capability_runtime': 'Path(__file__).resolve().parents[3]',
    # luna_integrations: CapabilityRuntime project_root was parents[2] from
    # modules/core/; after the move to modules/core/integrations/ it is
    # parents[3] (repo root).
    'integrations/luna_integrations': 'Path(__file__).resolve().parents[3]',
    # lok_model_router: the approximate price table default (ai_model_intelligence,
    # batch 6) resolves data/catalogs/MODEL_PRICES_AR.json from the repo root,
    # which is parents[3] from modules/core/providers/.
    'providers/lok_model_router': 'Path(__file__).resolve().parents[3]',
    # luna_avatar_behavior / luna_avatar_host: avatar asset lookups resolved
    # modules/avatar3d/... via parents[1] from modules/core/; after the move
    # to modules/core/ui_support/ they are parents[2] (same resolved paths —
    # verified against the facs catalog on disk).
    'ui_support/luna_avatar_behavior': 'Path(__file__).resolve().parents[2]',
    'ui_support/luna_avatar_host': 'Path(__file__).resolve().parents[2]',
    # luna_avatar_identity: the bundled identity manifest lives next to the
    # module; the lookup is relative to the module directory itself (no depth
    # change on the move), and the guard below requires it to stay present.
    'ui_support/luna_avatar_identity': 'Path(__file__).resolve().parent',
}

# اعتماديات اختيارية/خاصة بالنظام لا تتوفر في كل بيئات الاختبار.
# لا تُدرج PySide6 هنا؛ تخطي Qt محصور في الوحدات الرسومية التي تستورده فعليًا.
ENV_UNAVAILABLE_DEPS = {
    'numpy', 'msvcrt', 'winreg', '_winapi', 'nt', '_wmi',
}

QT_GRAPHICS_MODULES = {
    ('ui_support', 'luna_avatar_companion'),
    ('ui_support', 'luna_avatar_host'),
    ('ui_support', 'luna_holographic_control_room'),
    ('ui_support', 'luna_vrm_renderer'),
    ('core_vision', 'lok_visual_avatar'),
    ('core_vision', 'luna_avatar_display'),
    ('core_voice', 'lok_wake_word'),
}
QT_GRAPHICS_SHARED_LIBRARIES = ('libglib-2.0.so.0', 'libGL.so.1')


def _is_known_qt_graphics_import_error(domain: str, name: str, error: ImportError) -> bool:
    """Allow only known Qt widgets/renderers to skip missing Qt/system graphics libraries."""
    if (domain, name) not in QT_GRAPHICS_MODULES:
        return False
    missing = str(getattr(error, 'name', '') or '')
    if missing == 'PySide6' or missing.startswith('PySide6.'):
        return True
    message = str(error)
    return any(library in message for library in QT_GRAPHICS_SHARED_LIBRARIES)



def test_qt_graphics_import_skips_are_exact_and_module_scoped():
    missing_gl = ImportError(
        'libGL.so.1: cannot open shared object file: No such file or directory'
    )
    assert _is_known_qt_graphics_import_error(
        'ui_support', 'luna_vrm_renderer', missing_gl
    )
    assert not _is_known_qt_graphics_import_error(
        'agents', 'loky_agent_loop', missing_gl
    )
    assert not _is_known_qt_graphics_import_error(
        'ui_support', 'luna_control_room_layout', missing_gl
    )

    missing_other_library = ImportError(
        'libcustom-runtime.so.1: cannot open shared object file'
    )
    assert not _is_known_qt_graphics_import_error(
        'ui_support', 'luna_vrm_renderer', missing_other_library
    )
    missing_pyside = ImportError(
        "No module named 'PySide6'", name='PySide6'
    )
    assert _is_known_qt_graphics_import_error(
        'ui_support', 'luna_holographic_control_room', missing_pyside
    )
    missing_unrelated_package = ImportError(
        "No module named 'missing_runtime'", name='missing_runtime'
    )
    assert not _is_known_qt_graphics_import_error(
        'ui_support', 'luna_holographic_control_room', missing_unrelated_package
    )


def test_domain_impl_files_were_moved_verbatim():
    for domain, (_, modules, _) in MOVED_DOMAINS.items():
        for name in modules:
            key = f'{domain}/{name}'
            impl = (CORE / domain / f'{name}.py').read_text(encoding='utf-8')
            if key in __FILE___ADAPTATIONS:
                assert __FILE___ADAPTATIONS[key] in impl, \
                    f'{key} is exempted only for the documented depth adaptation'
            else:
                assert '__file__' not in impl, \
                    f'{domain}/{name} uses __file__ — path depth changed after move, needs documented adaptation'
            assert 'طبقة توافق' not in impl, f'{domain}/{name} impl must not be a shim'


def test_physical_move_counts_ignore_native_domain_modules():
    counts = _physical_moved_counts()
    # Only original flat modules with compatibility shims count as migrated.
    assert counts['memory'] == len(MEMORY_MODULES)
    assert counts['agents'] == len(AGENTS_MODULES)
    assert counts['providers'] == len(PROVIDERS_MODULES)
    assert counts['quality'] == len(QUALITY_MODULES)

def test_domain_map_doc_is_fresh():
    out = subprocess.run([sys.executable, str(ROOT / 'tools' / 'core_domain_map.py'),
                          '--check'], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_no_new_top_level_directory_collisions():
    for p in CORE.iterdir():
        if p.is_dir() and p.name not in ('__pycache__', 'memory', 'agents',
                                        'providers', 'quality',
                                        'core_foundation', 'features',
                                        'integrations', 'safety',
                                        'ui_support', 'core_vision',
                                        'core_voice'):
            raise AssertionError(
                f'untracked core subpackage {p.name}/ — add it to the domain map flow first')
