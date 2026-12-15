# خريطة مجالات modules/core

**مولّدة آليًا** بواسطة `tools/core_domain_map.py` (المرحلة 3، دفعة 6 — بند 1.2). لا تعدّلها يدويًا؛ عدّل القواعد أو جدول التجاوزات في الأداة ثم أعد التوليد.

أرقام «مستورد من خارج core» = عدد ملفات Python التي تستورد الوحدة من خارج `modules/core` (main/tests/modules/tools).
`⚠ لا يوجد مستورد خارجي معروف` = لا يستوردها ملف من main/tests/modules/tools حاليًا — قد تكون مستوردة داخليًا أو ديناميكيًا؛ مرشح مراجعة استخدام وليس حذفًا آليًا (قواعد الخطة).

## memory (16 وحدة) — منقول بالكامل (16/16)

- `loky_archive_index` — مستورد من خارج core: 7
- `loky_context` — مستورد من خارج core: 3
- `loky_correction_learning` — مستورد من خارج core: 3
- `loky_daily_memory` — مستورد من خارج core: 3
- `loky_data_control` — مستورد من خارج core: 2
- `loky_decision_journal` — مستورد من خارج core: 2
- `loky_dialog_memory` — مستورد من خارج core: 3
- `loky_dialogue_context` — مستورد من خارج core: 2
- `loky_embeddings` — مستورد من خارج core: 5
- `loky_experience_reasoning` — مستورد من خارج core: 2
- `loky_memory_factory` — مستورد من خارج core: 2
- `loky_memory_graphiti` — مستورد من خارج core: 4
- `loky_memory_mem0` — مستورد من خارج core: 3
- `loky_memory_plus` — مستورد من خارج core: 10
- `loky_vector_memory` — مستورد من خارج core: 1
- `luna_retention` — مستورد من خارج core: 2

## agents (29 وحدة) — منقول جزئيًا (28/29)

- `agent_task_lifecycle` — مستورد من خارج core: 4
- `computer_control` — مستورد من خارج core: 7
- `loky_agent_loop` — مستورد من خارج core: 13
- `loky_agents` — مستورد من خارج core: 14
- `loky_automation_planner` — مستورد من خارج core: 3
- `loky_browser_agent` — مستورد من خارج core: 5
- `loky_browser_extract` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_browser_use` — مستورد من خارج core: 2
- `loky_cognition` — مستورد من خارج core: 10
- `loky_compound_commands` — مستورد من خارج core: 1
- `loky_computer_agent` — مستورد من خارج core: 15
- `loky_confidence_meter` — مستورد من خارج core: 2
- `loky_control_sessions` — مستورد من خارج core: 7
- `loky_emotional_intelligence` — مستورد من خارج core: 3
- `loky_friend` — مستورد من خارج core: 2
- `loky_gradual_autonomy` — مستورد من خارج core: 2
- `loky_legacy_agent_loop` — مستورد من خارج core: 1
- `loky_parallel_agents` — مستورد من خارج core: 2
- `loky_parallel_solutions` — مستورد من خارج core: 2
- `loky_pc_remote` — مستورد من خارج core: 8
- `loky_temporal_perception` — مستورد من خارج core: 2
- `loky_windows_native` — مستورد من خارج core: 8
- `loky_windows_uia` — مستورد من خارج core: 2
- `loky_work_sessions` — مستورد من خارج core: 1
- `luna_agent_teams` — مستورد من خارج core: 7
- `luna_browser_sessions` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `luna_subagents` — مستورد من خارج core: 8
- `luna_windows_sandbox` — مستورد من خارج core: 6
- `veio_windows_tree` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف

## voice (7 وحدة) — منقول بالكامل (7/7)

- `lok_wake_word` — مستورد من خارج core: 1
- `loky_sherpa_vad` — مستورد من خارج core: 1
- `loky_speech` — مستورد من خارج core: 14
- `loky_turn_detection` — مستورد من خارج core: 2
- `loky_voice_services` — مستورد من خارج core: 5
- `luna_emotion_prosody` — مستورد من خارج core: 2
- `luna_voice_profiles` — مستورد من خارج core: 9

## vision (2 وحدة) — منقول بالكامل (2/2)

- `lok_visual_avatar` — مستورد من خارج core: 2
- `luna_avatar_display` — مستورد من خارج core: 2

## safety (10 وحدة)

- `loky_audio_gate` — مستورد من خارج core: 2
- `loky_chat_audit` — مستورد من خارج core: 2
- `loky_forensics_lab` — مستورد من خارج core: 2
- `loky_resource_budgets` — مستورد من خارج core: 1
- `loky_safety_net` — مستورد من خارج core: 11
- `loky_source_rights` — مستورد من خارج core: 2
- `loky_thermal_guard` — مستورد من خارج core: 1
- `luna_gate` — مستورد من خارج core: 35
- `veio_approval_inbox` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_command_risk` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف

## providers (10 وحدة) — منقول بالكامل (10/10)

- `lok_model_router` — مستورد من خارج core: 9
- `lok_web` — مستورد من خارج core: 13
- `loky_deepeval` — مستورد من خارج core: 2
- `loky_eval` — مستورد من خارج core: 5
- `loky_eval_deepeval` — مستورد من خارج core: 2
- `loky_litellm_backend` — مستورد من خارج core: 2
- `loky_mode_router` — مستورد من خارج core: 4
- `loky_providers` — مستورد من خارج core: 3
- `loky_v5_auto_router` — مستورد من خارج core: 5
- `provider_registry` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف

## foundation (19 وحدة) — منقول بالكامل (19/19)

- `lok_assistant_profiles` — مستورد من خارج core: 7
- `lok_automations` — مستورد من خارج core: 2
- `lok_capabilities` — مستورد من خارج core: 27
- `lok_core` — مستورد من خارج core: 3
- `lok_feature_catalog` — مستورد من خارج core: 1
- `lok_partial_features` — مستورد من خارج core: 10
- `loky_error_log` — مستورد من خارج core: 3
- `loky_focus_mode` — مستورد من خارج core: 3
- `loky_foundation` — مستورد من خارج core: 9
- `loky_notification_center` — مستورد من خارج core: 2
- `loky_notify` — مستورد من خارج core: 4
- `loky_release_manager` — مستورد من خارج core: 2
- `loky_system_registry` — مستورد من خارج core: 6
- `loky_v5_capabilities` — مستورد من خارج core: 3
- `luna_capability_runtime` — مستورد من خارج core: 7
- `luna_system_diagnostics` — مستورد من خارج core: 3
- `veio_background_jobs` — مستورد من خارج core: 3
- `veio_session_event_store` — مستورد من خارج core: 4
- `veio_tool_registry` — مستورد من خارج core: 3

## features (55 وحدة)

- `loky_auto_documentation` — مستورد من خارج core: 1
- `loky_briefing` — مستورد من خارج core: 2
- `loky_capability_benchmark` — مستورد من خارج core: 3
- `loky_creative_intelligence` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_decision_simulator` — مستورد من خارج core: 1
- `loky_deep_research` — مستورد من خارج core: 4
- `loky_document_diff` — مستورد من خارج core: 2
- `loky_document_tools` — مستورد من خارج core: 2
- `loky_evolution_map` — مستورد من خارج core: 1
- `loky_experiment_branches` — مستورد من خارج core: 2
- `loky_extra_hub` — مستورد من خارج core: 4
- `loky_extras` — مستورد من خارج core: 4
- `loky_finance_vault` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_finetuning` — مستورد من خارج core: 2
- `loky_group1` — مستورد من خارج core: 3
- `loky_group10` — مستورد من خارج core: 4
- `loky_group11` — مستورد من خارج core: 4
- `loky_group12` — مستورد من خارج core: 2
- `loky_group13` — مستورد من خارج core: 3
- `loky_group2` — مستورد من خارج core: 6
- `loky_group3` — مستورد من خارج core: 4
- `loky_group4` — مستورد من خارج core: 3
- `loky_group5` — مستورد من خارج core: 3
- `loky_group6` — مستورد من خارج core: 4
- `loky_group7` — مستورد من خارج core: 4
- `loky_group8` — مستورد من خارج core: 4
- `loky_group9` — مستورد من خارج core: 3
- `loky_hub` — مستورد من خارج core: 2
- `loky_hybrid_runtime` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_life_os` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_patch` — مستورد من خارج core: 2
- `loky_personal_coach` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_project_map` — مستورد من خارج core: 2
- `loky_project_portfolio` — مستورد من خارج core: 2
- `loky_qwencleo` — مستورد من خارج core: 1
- `loky_skill_creator` — مستورد من خارج core: 2
- `loky_skill_security` — مستورد من خارج core: 4
- `loky_skills` — مستورد من خارج core: 9
- `loky_skills_assessment` — مستورد من خارج core: 2
- `loky_time_intelligence` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_unified` — مستورد من خارج core: 4
- `loky_unified_architecture` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_user_experiment_log` — مستورد من خارج core: 1
- `luna_git_worktrees` — مستورد من خارج core: 2
- `veio_artifact_workspace` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_avatar_bridge` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_control_lock` — مستورد من خارج core: 2
- `veio_conversation_intelligence` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_durable_runner` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_model_capabilities` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_proactive_v2` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_project_activation` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_project_workspace` — مستورد من خارج core: 1
- `veio_task_board` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `veio_team_planner` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف

## integrations (16 وحدة)

- `app_credentials` — مستورد من خارج core: 2
- `loky_extensions` — مستورد من خارج core: 2
- `loky_file_relations` — مستورد من خارج core: 2
- `loky_link` — مستورد من خارج core: 5
- `loky_office_com` — مستورد من خارج core: 0 ⚠ لا يوجد مستورد خارجي معروف
- `loky_office_package` — مستورد من خارج core: 2
- `loky_plugin_runtime` — مستورد من خارج core: 4
- `loky_plugin_signatures` — مستورد من خارج core: 2
- `luna_data_analysis` — مستورد من خارج core: 4
- `luna_docling` — مستورد من خارج core: 2
- `luna_duckdb_analysis` — مستورد من خارج core: 2
- `luna_file_search` — مستورد من خارج core: 3
- `luna_google_calendar` — مستورد من خارج core: 2
- `luna_integrations` — مستورد من خارج core: 8
- `luna_oauth` — مستورد من خارج core: 4
- `veio_link_transport` — مستورد من خارج core: 2

## quality (9 وحدة) — منقول جزئيًا (8/9)

- `loky_hidden_dependencies` — مستورد من خارج core: 2
- `loky_hypothesis_lab` — مستورد من خارج core: 1
- `loky_knowledge_gap_detector` — مستورد من خارج core: 1
- `loky_quality_lab` — مستورد من خارج core: 1
- `loky_regression_detector` — مستورد من خارج core: 1
- `loky_task_checkpoints` — مستورد من خارج core: 2
- `loky_task_evidence` — مستورد من خارج core: 2
- `luna_accuracy` — مستورد من خارج core: 3
- `luna_forecasting` — مستورد من خارج core: 4

## ui_support (20 وحدة)

- `lok_avatars` — مستورد من خارج core: 3
- `lok_brand` — مستورد من خارج core: 2
- `loky_persona` — مستورد من خارج core: 5
- `loky_social_engine` — مستورد من خارج core: 5
- `luna_avatar_behavior` — مستورد من خارج core: 9
- `luna_avatar_companion` — مستورد من خارج core: 2
- `luna_avatar_director` — مستورد من خارج core: 2
- `luna_avatar_gaze` — مستورد من خارج core: 2
- `luna_avatar_host` — مستورد من خارج core: 1
- `luna_avatar_identity` — مستورد من خارج core: 3
- `luna_avatar_interaction_contract` — مستورد من خارج core: 3
- `luna_avatar_look` — مستورد من خارج core: 3
- `luna_avatar_performance` — مستورد من خارج core: 5
- `luna_avatar_presentation` — مستورد من خارج core: 5
- `luna_control_room_layout` — مستورد من خارج core: 3
- `luna_holographic_control_room` — مستورد من خارج core: 2
- `luna_persona_profile` — مستورد من خارج core: 5
- `luna_personality_engine` — مستورد من خارج core: 1
- `luna_vrm_renderer` — مستورد من خارج core: 2
- `personal_systems_ui_helpers` — مستورد من خارج core: 2

## الحالة

- كل وحدة مصنَّفة نُقلت فعليًا إلى مجلد مجالها تحت `modules/core/` مع طبقة توافق في المسارات القديمة (توجيه وحدة عبر sys.modules — الهوية والحالة بلا ازدواج). الاستثناءان محجوزان بقرار المالك ولم يُنقلا: `loky_legacy_agent_loop` (agents) و`loky_quality_lab` (quality) — لا تُنقلان آليًا.
- الحزمتان الفيزيائيتان `core_vision/` و`core_voice/` (وكذلك `core_foundation/`) مقصودتان: تجنّب حجب حزم modules/vision وmodules/voice وmodules/foundation الحقيقية عندما تكون modules/core على sys.path.
