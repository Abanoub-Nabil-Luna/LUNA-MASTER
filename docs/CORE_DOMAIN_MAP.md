# خريطة مجالات modules/core

**مولّدة آليًا** بواسطة `tools/core_domain_map.py` (المرحلة 3، دفعة 6 — بند 1.2). لا تعدّلها يدويًا؛ عدّل القواعد أو جدول التجاوزات في الأداة ثم أعد التوليد.

أرقام «مستورد من خارج core» = عدد ملفات Python التي تستورد الوحدة من خارج `modules/core` (main/tests/modules/tools).
`⚠ لا يوجد مستورد خارجي معروف` = لا يستوردها ملف من main/tests/modules/tools حاليًا — قد تكون مستوردة داخليًا أو ديناميكيًا؛ مرشح مراجعة استخدام وليس حذفًا آليًا (قواعد الخطة).

## memory (16 وحدة) — منقول بالكامل (16/16)

- `loky_archive_index` — مستورد من خارج core: 2
- `loky_context` — مستورد من خارج core: 3
- `loky_correction_learning` — مستورد من خارج core: 2
- `loky_daily_memory` — مستورد من خارج core: 2
- `loky_data_control` — مستورد من خارج core: 2
- `loky_decision_journal` — مستورد من خارج core: 1
- `loky_dialog_memory` — مستورد من خارج core: 2
- `loky_dialogue_context` — مستورد من خارج core: 1
- `loky_embeddings` — مستورد من خارج core: 3
- `loky_experience_reasoning` — مستورد من خارج core: 1
- `loky_memory_factory` — مستورد من خارج core: 2
- `loky_memory_graphiti` — مستورد من خارج core: 4
- `loky_memory_mem0` — مستورد من خارج core: 3
- `loky_memory_plus` — مستورد من خارج core: 9
- `loky_vector_memory` — مستورد من خارج core: 1
- `luna_retention` — مستورد من خارج core: 1

## agents (25 وحدة)

- `agent_task_lifecycle` — مستورد من خارج core: 3
- `computer_control` — مستورد من خارج core: 6
- `loky_agent_loop` — مستورد من خارج core: 7
- `loky_agents` — مستورد من خارج core: 7
- `loky_automation_planner` — مستورد من خارج core: 2
- `loky_browser_agent` — مستورد من خارج core: 4
- `loky_browser_use` — مستورد من خارج core: 1
- `loky_cognition` — مستورد من خارج core: 6
- `loky_compound_commands` — مستورد من خارج core: 1
- `loky_computer_agent` — مستورد من خارج core: 9
- `loky_confidence_meter` — مستورد من خارج core: 1
- `loky_control_sessions` — مستورد من خارج core: 5
- `loky_emotional_intelligence` — مستورد من خارج core: 2
- `loky_friend` — مستورد من خارج core: 2
- `loky_gradual_autonomy` — مستورد من خارج core: 1
- `loky_legacy_agent_loop` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_parallel_agents` — مستورد من خارج core: 2
- `loky_parallel_solutions` — مستورد من خارج core: 1
- `loky_pc_remote` — مستورد من خارج core: 7
- `loky_temporal_perception` — مستورد من خارج core: 1
- `loky_windows_native` — مستورد من خارج core: 4
- `loky_windows_uia` — مستورد من خارج core: 1
- `loky_work_sessions` — مستورد من خارج core: 1
- `luna_subagents` — مستورد من خارج core: 2
- `luna_windows_sandbox` — مستورد من خارج core: 3

## voice (6 وحدة)

- `lok_wake_word` — مستورد من خارج core: 1
- `loky_speech` — مستورد من خارج core: 11
- `loky_turn_detection` — مستورد من خارج core: 1
- `loky_voice_services` — مستورد من خارج core: 4
- `luna_emotion_prosody` — مستورد من خارج core: 1
- `luna_voice_profiles` — مستورد من خارج core: 6

## vision (2 وحدة)

- `lok_visual_avatar` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `luna_avatar_display` — مستورد من خارج core: 2

## safety (9 وحدة)

- `loky_audio_gate` — مستورد من خارج core: 1
- `loky_chat_audit` — مستورد من خارج core: 2
- `loky_forensics_lab` — مستورد من خارج core: 2
- `loky_resource_budgets` — مستورد من خارج core: 1
- `loky_safety_net` — مستورد من خارج core: 6
- `loky_source_rights` — مستورد من خارج core: 1
- `loky_thermal_guard` — مستورد من خارج core: 1
- `luna_gate` — مستورد من خارج core: 20
- `veio_approval_inbox` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف

## providers (9 وحدة)

- `lok_model_router` — مستورد من خارج core: 6
- `lok_web` — مستورد من خارج core: 8
- `loky_deepeval` — مستورد من خارج core: 1
- `loky_eval` — مستورد من خارج core: 4
- `loky_eval_deepeval` — مستورد من خارج core: 2
- `loky_litellm_backend` — مستورد من خارج core: 1
- `loky_mode_router` — مستورد من خارج core: 3
- `loky_providers` — مستورد من خارج core: 3
- `loky_v5_auto_router` — مستورد من خارج core: 5

## foundation (19 وحدة)

- `lok_assistant_profiles` — مستورد من خارج core: 6
- `lok_automations` — مستورد من خارج core: 2
- `lok_capabilities` — مستورد من خارج core: 21
- `lok_core` — مستورد من خارج core: 3
- `lok_feature_catalog` — مستورد من خارج core: 1
- `lok_partial_features` — مستورد من خارج core: 10
- `loky_error_log` — مستورد من خارج core: 1
- `loky_focus_mode` — مستورد من خارج core: 2
- `loky_foundation` — مستورد من خارج core: 9
- `loky_notification_center` — مستورد من خارج core: 1
- `loky_notify` — مستورد من خارج core: 4
- `loky_release_manager` — مستورد من خارج core: 1
- `loky_system_registry` — مستورد من خارج core: 3
- `loky_v5_capabilities` — مستورد من خارج core: 3
- `luna_capability_runtime` — مستورد من خارج core: 2
- `luna_system_diagnostics` — مستورد من خارج core: 1
- `veio_background_jobs` — مستورد من خارج core: 2
- `veio_session_event_store` — مستورد من خارج core: 2
- `veio_tool_registry` — مستورد من خارج core: 1

## features (37 وحدة)

- `loky_auto_documentation` — مستورد من خارج core: 1
- `loky_briefing` — مستورد من خارج core: 2
- `loky_capability_benchmark` — مستورد من خارج core: 2
- `loky_document_tools` — مستورد من خارج core: 1
- `loky_evolution_map` — مستورد من خارج core: 1
- `loky_experiment_branches` — مستورد من خارج core: 1
- `loky_extra_hub` — مستورد من خارج core: 2
- `loky_extras` — مستورد من خارج core: 4
- `loky_finetuning` — مستورد من خارج core: 2
- `loky_group1` — مستورد من خارج core: 3
- `loky_group10` — مستورد من خارج core: 4
- `loky_group11` — مستورد من خارج core: 4
- `loky_group12` — مستورد من خارج core: 2
- `loky_group13` — مستورد من خارج core: 2
- `loky_group2` — مستورد من خارج core: 5
- `loky_group3` — مستورد من خارج core: 3
- `loky_group4` — مستورد من خارج core: 3
- `loky_group5` — مستورد من خارج core: 3
- `loky_group6` — مستورد من خارج core: 3
- `loky_group7` — مستورد من خارج core: 3
- `loky_group8` — مستورد من خارج core: 3
- `loky_group9` — مستورد من خارج core: 3
- `loky_hub` — مستورد من خارج core: 2
- `loky_hybrid_runtime` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_patch` — مستورد من خارج core: 2
- `loky_project_map` — مستورد من خارج core: 2
- `loky_project_portfolio` — مستورد من خارج core: 2
- `loky_qwencleo` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_skill_security` — مستورد من خارج core: 1
- `loky_skills` — مستورد من خارج core: 5
- `loky_skills_assessment` — مستورد من خارج core: 1
- `loky_unified` — مستورد من خارج core: 4
- `loky_unified_architecture` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_user_experiment_log` — مستورد من خارج core: 1
- `veio_durable_runner` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_proactive_v2` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_task_board` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف

## integrations (13 وحدة)

- `loky_extensions` — مستورد من خارج core: 2
- `loky_file_relations` — مستورد من خارج core: 1
- `loky_link` — مستورد من خارج core: 3
- `loky_office_package` — مستورد من خارج core: 1
- `loky_plugin_runtime` — مستورد من خارج core: 3
- `loky_plugin_signatures` — مستورد من خارج core: 2
- `luna_data_analysis` — مستورد من خارج core: 2
- `luna_docling` — مستورد من خارج core: 1
- `luna_duckdb_analysis` — مستورد من خارج core: 1
- `luna_file_search` — مستورد من خارج core: 2
- `luna_google_calendar` — مستورد من خارج core: 1
- `luna_integrations` — مستورد من خارج core: 6
- `luna_oauth` — مستورد من خارج core: 2

## quality (9 وحدة)

- `loky_hidden_dependencies` — مستورد من خارج core: 1
- `loky_hypothesis_lab` — مستورد من خارج core: 1
- `loky_knowledge_gap_detector` — مستورد من خارج core: 1
- `loky_quality_lab` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_regression_detector` — مستورد من خارج core: 1
- `loky_task_checkpoints` — مستورد من خارج core: 1
- `loky_task_evidence` — مستورد من خارج core: 1
- `luna_accuracy` — مستورد من خارج core: 3
- `luna_forecasting` — مستورد من خارج core: 3

## ui_support (17 وحدة)

- `lok_avatars` — مستورد من خارج core: 3
- `lok_brand` — مستورد من خارج core: 1
- `loky_persona` — مستورد من خارج core: 3
- `loky_social_engine` — مستورد من خارج core: 4
- `luna_avatar_behavior` — مستورد من خارج core: 6
- `luna_avatar_companion` — مستورد من خارج core: 2
- `luna_avatar_director` — مستورد من خارج core: 1
- `luna_avatar_gaze` — مستورد من خارج core: 1
- `luna_avatar_host` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `luna_avatar_identity` — مستورد من خارج core: 1
- `luna_avatar_interaction_contract` — مستورد من خارج core: 2
- `luna_avatar_performance` — مستورد من خارج core: 3
- `luna_avatar_presentation` — مستورد من خارج core: 2
- `luna_control_room_layout` — مستورد من خارج core: 2
- `luna_holographic_control_room` — مستورد من خارج core: 2
- `luna_persona_profile` — مستورد من خارج core: 1
- `luna_vrm_renderer` — مستورد من خارج core: 1

## الحالة

- `memory`: نُقلت فعليًا 16 من 16 وحدة إلى `modules/core/memory/` مع طبقة توافق في المسارات القديمة (دفعة 6). الباقي مصنَّف هنا ولم يُنقل بعد — راجع استيراداته واختباراته قبل نقله.
- بقية المجالات: مصنّفة وموثقة هنا؛ النقل الفعلي يجري دفعةً لكل مجال مع طبقة توافق وقياس كامل مقابل الأساس.
