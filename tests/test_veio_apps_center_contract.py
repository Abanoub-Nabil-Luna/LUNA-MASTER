from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
APPS = (ROOT / "modules" / "ui" / "veio_apps_center.py").read_text(encoding="utf-8")
CREDENTIALS = (ROOT / "modules" / "core" / "integrations" / "app_credentials.py").read_text(encoding="utf-8")
OAUTH = (ROOT / "modules" / "core" / "integrations" / "luna_oauth.py").read_text(encoding="utf-8")
EXTENSIONS = (ROOT / "modules" / "core" / "integrations" / "loky_extensions.py").read_text(encoding="utf-8")


def _block(source: str, start: str, end: str) -> str:
    left = source.index(start)
    right = source.index(end, left + len(start))
    return source[left:right]


def test_new_apps_sources_parse_as_python():
    for source in (MAIN, APPS, CREDENTIALS, OAUTH, EXTENSIONS):
        ast.parse(source)


def test_unified_apps_page_is_wired_before_chat_can_use_saved_model_credentials():
    store_init = MAIN.index("APP_CREDENTIAL_STORE = AppCredentialStore()")
    store_load = MAIN.index("APP_CREDENTIAL_STORE.load_into(os.environ)")
    integration_init = MAIN.index("INTEGRATIONS = IntegrationHub(")
    model_router_init = MAIN.index("MODEL_ROUTER = ModelRouter.from_env()")
    apps_page = MAIN.index("settings_manage_apps_page = open_apps_center(")
    assert store_init < store_load < integration_init < model_router_init < apps_page
    assert "authorize_network=_grant_agent_permission" in MAIN
    assert "settings_manage_tabs.addTab(settings_manage_apps_page, 'التطبيقات وSkills')" in MAIN


def test_apps_page_has_plus_cards_for_apps_models_and_existing_skills_store():
    assert 'plus = QPushButton("+")' in APPS
    assert "tabs.addTab(apps_page, \"التطبيقات\")" in APPS
    assert "tabs.addTab(models_page, \"نماذج الذكاء\")" in APPS
    assert "tabs.addTab(skills_page, \"Skills وPlugins\")" in APPS
    assert "skills_store = open_extensions_dialog(" in APPS
    assert "manager.list_mcp_servers()" in APPS


def test_oauth_connection_requires_ui_consent_and_one_use_central_network_grant():
    body = _block(APPS, "def start_oauth_connection(", "def test_custom_mcp_connection(")
    assert "QMessageBox.question(" in body
    assert 'authorize_network("network", permission_description)' in body
    assert body.index("QMessageBox.question(") < body.index("authorize_network(")
    assert body.index("authorize_network(") < body.index("persist=True")
    assert body.index("persist=True") < body.index("_add_oauth_server(")
    assert body.index("_add_oauth_server(") < body.index("manager.connect_mcp_oauth(")
    assert "MCP server {configured_item['mcp_name']}: tools/list" in body
    assert "persist=False" in body


def test_saved_oauth_settings_are_checked_before_reusing_existing_server_name():
    body = _block(APPS, "def _add_oauth_server(", "def _card_status(")
    assert 'str(row.get("url", "")) != str(item["endpoint"])' in body
    assert 'row.get("oauth_enabled") is not True' in body
    assert 'row.get("oauth_scope", "")' in body
    assert 'row.get("oauth_auth_method", "none")' in body
    assert "لم نغيّر أي إعداد موجود" in body


def test_linear_uses_the_official_readonly_endpoint():
    item = _block(APPS, '"id": "linear"', '"id": "atlassian"')
    assert '"endpoint": "https://mcp.linear.app/mcp/readonly"' in item
    assert "Dynamic Client Registration" in item


def test_google_workspace_uses_static_oauth_client_and_non_elicitation_readonly_endpoints():
    for service, endpoint, scope in (
        ("google_gmail", "https://gmailmcp.googleapis.com/mcp/v1self", "gmail.readonly"),
        ("google_drive", "https://drivemcp.googleapis.com/mcp/v1self", "drive.readonly"),
        ("google_calendar", "https://calendarmcp.googleapis.com/mcp/v1self", "calendar.readonly"),
        ("google_docs", "https://docsmcp.googleapis.com/mcp/v1self", "documents.readonly"),
        ("google_sheets", "https://sheetsmcp.googleapis.com/mcp/v1self", "spreadsheets.readonly"),
        ("google_tasks", "https://tasksmcp.googleapis.com/mcp/v1self", "tasks.readonly"),
        ("google_slides", "https://slidesmcp.googleapis.com/mcp/v1self", "presentations.readonly"),
        ("google_chat", "https://chatmcp.googleapis.com/mcp/v1self", "chat.messages.readonly"),
        ("google_people", "https://people.googleapis.com/mcp/v1", "contacts.readonly"),
    ):
        item = _block(APPS, f'"id": "{service}"', '"id": "slack"' if service == "google_people" else '"id": "google_' )
        assert endpoint in item
        assert scope in item
        assert '"kind": "oauth_static"' in item
        assert "GOOGLE_CLIENT_ID_ENV" in item
        assert "GOOGLE_CLIENT_SECRET_ENV" in item


def test_slack_is_not_falsely_treated_as_dynamic_client_registration():
    item = _block(APPS, '"id": "slack"', '"id": "notion"')
    assert '"kind": "oauth_registered"' in item
    assert "لا يقبل Dynamic Client Registration" in item


def test_asana_v2_requires_registered_mcp_app_and_uses_resource_metadata():
    item = _block(APPS, '"id": "asana"', '"id": "notion"')
    assert '"endpoint": "https://mcp.asana.com/v2/mcp"' in item
    assert '"kind": "oauth_static"' in item
    assert '"oauth_scope": ""' in item
    assert '"oauth_method": "client_secret_post"' in item
    assert "لا يدعم Dynamic Client Registration" in item
    assert "Protected Resource Metadata" in item


def test_notion_uses_the_official_streamable_http_oauth_endpoint():
    item = _block(APPS, '"id": "notion"', '"id": "github"')
    assert '"kind": "oauth"' in item
    assert '"endpoint": "https://mcp.notion.com/mcp"' in item
    assert '"oauth_method": "none"' in item
    assert "Dynamic Client Registration" in item


def test_google_shared_client_and_elicitation_limit_are_explained_in_the_sign_in_page():
    assert "GOOGLE_CLIENT_ID_ENV" in APPS
    assert "Gmail وDrive وCalendar وDocs وSheets وTasks وSlides وChat وPeople" in APPS
    assert "form elicitation" in APPS
    assert "/mcp/v1self" in APPS


def test_custom_api_key_mcp_connection_is_separately_consent_gated():
    block = _block(APPS, "def test_custom_mcp_connection(", "def remove_app_configuration(")
    assert "QMessageBox.question(" in block
    assert 'exact_description = f"MCP server {name}: tools/list"' in block
    assert 'authorize_network("network", exact_description)' in block
    assert 'for operation in ("initialize", "tools/list")' not in block
    assert "initialize handshake internally" in block
    assert "integration_hub.test(name)" in block


def test_model_keys_are_saved_via_credential_store_not_integrations_json():
    assert "credential_store.set_secret(item[\"key_env\"], value)" in APPS
    assert "credential_store.set_secret(item[\"key_env\"], key_input.text())" in APPS
    assert "test_custom_mcp_connection(item, dialog, state)" in APPS
    assert 'self.path = self.root / "apps.bin"' in CREDENTIALS
    assert "_MAGIC = b\"VEIO-APP-CREDENTIALS-1:\"" in CREDENTIALS
    assert "CryptProtectData" in OAUTH
    assert "لا يتم حفظ أي سر كنص صريح" in CREDENTIALS


def test_custom_mcp_keys_and_oauth_client_secrets_go_to_dpapi():
    body = _block(APPS, "def _build_custom_mcp_form(", "def open_model_dialog(")
    assert "credential_store.set_secret(key_env, secret.text())" in body
    assert "credential_store.set_secret(client_secret_env, client_secret.text())" in body
    assert "manager.add_mcp_server(" in body
    assert "manager.remove_mcp_server(server_name)" in body


def test_gpt_63_astra_is_an_explicit_model_card_not_a_fake_responses_harness():
    assert '"name": "GPT-6.3 Astra"' in APPS
    assert '"model": "gpt-6.3-astra"' in APPS
    assert '"model": "claude-opus-5-5"' in APPS
    assert '"name": "Notion"' in APPS
    assert '"name": "NVIDIA NIM"' in APPS
    assert '"name": "Mistral"' in APPS
    assert '"name": "Qwen"' in APPS
    assert '"id": "notion"' in APPS
    assert "Responses المتقدمة" in APPS
    assert "authorize_network=_grant_agent_permission" in MAIN


def test_oauth_client_secrets_are_not_saved_before_consent_and_central_grant():
    save = _block(APPS, "def save_static_client_credentials(", "def start_oauth_connection(")
    assert save.index("if persist:") < save.index("credential_store.set_secret(")
    body = _block(APPS, "def start_oauth_connection(", "def test_custom_mcp_connection(")
    assert body.index("persist=False") < body.index("QMessageBox.question(")
    assert body.index("QMessageBox.question(") < body.index("authorize_network(")
    assert body.index("authorize_network(") < body.index("persist=True")


def test_saved_oauth_status_does_not_hide_missing_client_configuration():
    body = _block(APPS, "def _card_status(", "def open_apps_center(")
    assert body.index('not row.get("configured", True)') < body.index('row.get("oauth_session_saved")')


def test_oauth_scopes_and_custom_mcp_apps_are_restored_after_restart():
    assert 'scope_input.setObjectName("oauthScopes")' in APPS
    assert "catalog_server_names = {" in APPS
    assert "for saved_server in manager.list_mcp_servers():" in APPS
    assert "register_custom_app(saved_server)" in APPS
    assert '"oauth_scope": str(record.get("oauth_scope", "") or "")' in APPS
    assert '"oauth_scope": str(item.get("oauth_scope", "") or "")' in EXTENSIONS
    assert '"oauth_auth_method": str(item.get("oauth_auth_method", "none") or "none")' in EXTENSIONS


def test_app_configuration_can_be_removed_without_deleting_shared_provider_credentials():
    assert "def remove_app_configuration(" in APPS
    assert 'manager.remove_mcp_server(item["mcp_name"])' in APPS
    assert 'str(item.get("id", "")).startswith("custom:")' in APPS
    assert "Google Client ID/Secret" in APPS
    assert 'item["oauth_scope"] = scope_input.text().strip()' in APPS


def test_restricted_providers_are_not_misrepresented_as_signin_ready():
    figma = _block(APPS, '"id": "figma"', '"id": "vercel"')
    vercel = _block(APPS, '"id": "vercel"', '"id": "custom_mcp"')
    assert '"kind": "restricted"' in figma and '"status": "approval_required"' in figma
    assert '"kind": "restricted"' in vercel and '"status": "approval_required"' in vercel
    assert "https://mcp.figma.com/mcp" in figma
    assert "https://mcp.vercel.com" in vercel


def test_main_wires_user_scoped_durable_connection_index_without_replacing_oauth_store():
    assert "ConnectionManager(" in MAIN
    assert "_USER_SKILLS_ROOT.parent / 'connections.json'" in MAIN
    assert "connection_manager=APP_CONNECTIONS" in MAIN
    assert "APP_CONNECTIONS = None" in MAIN
    assert "app_connection_store_unavailable" in MAIN
    assert "MCPTokenStorage" in OAUTH
    assert "CryptProtectData" in OAUTH


def test_extension_manager_records_oauth_lifecycle_without_persisting_tokens():
    source = (ROOT / "modules" / "core" / "integrations" / "loky_extensions.py").read_text(encoding="utf-8")
    assert "connection_manager: ConnectionManager | None = None" in source
    assert "def _sync_oauth_connection(" in source
    assert 'provider="mcp"' in source
    connect = _block(source, "def connect_mcp_oauth(", "def disconnect_mcp_oauth(")
    assert "client.list_tools()" in connect
    assert "self._sync_oauth_connection" in connect
    assert "token_ref=" not in connect
    disconnect = _block(source, "def disconnect_mcp_oauth(", "def remove_mcp_server(")
    assert "clear_oauth_credentials" in disconnect
    assert "connection_manager.revoke" in disconnect


def test_connection_control_plane_is_composed_and_injected_into_apps_center():
    assert "ConnectionControlPlane(" in MAIN
    assert "APP_CONNECTION_CONTROL = None" in MAIN
    assert "connection_control_plane=APP_CONNECTION_CONTROL" in MAIN
    control_source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "ConnectionHealthMonitor" in control_source
    assert "ConnectionUsageLedger" in control_source


def test_apps_center_runs_scope_preflight_before_any_network_grant_or_oauth_login():
    body = _block(APPS, "def start_oauth_connection(", "def test_custom_mcp_connection(")
    assert "_assess_oauth_scope_request(configured_item, scope_policy)" in body
    assert "scope_assessment.decision is ScopeDecision.DENY" in body
    assert "scope_assessment.decision is ScopeDecision.REVIEW" in body
    assert body.index("_assess_oauth_scope_request(") < body.index("authorize_network(")
    assert body.index("ScopeDecision.DENY") < body.index("manager.connect_mcp_oauth(")
    assert body.index("ScopeDecision.REVIEW") < body.index("manager.connect_mcp_oauth(")
    assert "بديل أقل صلاحية" in body


def test_oauth_scope_namespace_mapping_uses_reviewed_provider_catalogues():
    helper = _block(APPS, "def _oauth_scope_provider(", "def _card_status(")
    assert 'app_id.startswith("google_")' in helper
    assert '"slack": "slack"' in helper
    assert '"notion": "notion"' in helper
    assert '"github": "github"' in helper
    assert '"linear": "linear"' in helper
    assert '"atlassian": "atlassian"' in helper
    assert 'return known.get(app_id, "mcp")' in helper


def test_dynamic_oauth_apps_without_declared_scopes_are_not_given_fake_scope_grants():
    helper = _block(APPS, "def _assess_oauth_scope_request(", "def _card_status(")
    assert "if not scopes:" in helper
    assert "return None" in helper
    assert "evaluator.assess(_oauth_scope_provider(item), scopes)" in helper


def test_provider_registry_store_is_user_scoped_and_fail_closed():
    assert "ProviderRegistryStore(" in MAIN
    assert "_USER_SKILLS_ROOT.parent / 'providers.json'" in MAIN
    assert "provider_registry=APP_PROVIDER_REGISTRY" in MAIN
    assert "provider_registry_store_unavailable" in MAIN
    assert "class ProviderRegistryStore" in (
        ROOT / "modules" / "integration" / "provider_registry_store.py"
    ).read_text(encoding="utf-8")


def test_connection_backup_is_restricted_to_token_free_metadata():
    source = (ROOT / "modules" / "integration" / "connection_backup.py").read_text(encoding="utf-8")
    assert "restore_revoked(" in source
    assert "token_ref" not in source[source.index("def apply_import("):]
    assert "explicit confirmation digest" in source
    assert "imported_records_will_be_revoked" in source


def test_control_plane_exposes_preview_and_confirmed_backup_methods():
    source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "export_connection_metadata_backup" in source
    assert "preview_connection_metadata_import" in source
    assert "apply_connection_metadata_import" in source
    assert "ConnectionBackupManager" in source


def test_connection_activity_service_is_wired_through_the_control_plane():
    assert "ConnectionActivityLedger(" in MAIN
    assert "connection_activity.json" in MAIN
    assert "activity_ledger=APP_CONNECTION_ACTIVITY" in MAIN
    source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "verify_activity_history" in source
    assert "query_activity" in source
    assert "export_activity_history" in source


def test_connection_activity_ledger_never_serializes_account_or_token_values():
    source = (ROOT / "modules" / "integration" / "connection_activity.py").read_text(encoding="utf-8")
    assert '"account"' in source
    assert '"email"' in source
    assert '"access_token"' in source
    assert "ConnectionActivityEvent" in source
    assert "previous_digest" in source
    assert "event_digest" in source


def test_activity_audit_projection_drops_personal_and_unknown_fields():
    assert "def project_connection_activity_payload(payload):" in MAIN
    assert "allowed = {" in MAIN
    helper = _block(
        MAIN,
        "def project_connection_activity_payload(",
        "def _audit_connection_activity(",
    )
    for field in ("'provider'", "'action'", "'status'", "'decision'", "'reason_code'"):
        assert field in helper
    for field in ("'account'", "'email'", "'access_token'", "'refresh_token'", "'payload'"):
        assert field not in helper


def test_oauth_flow_guard_and_provider_lifecycle_are_composed_in_control_plane():
    source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "OAuthFlowGuard(" in source
    assert "def begin_oauth_flow(" in source
    assert "def validate_oauth_callback(" in source
    assert "ProviderLifecycleManager(" in source
    assert "def prepare_provider_install(" in source
    assert "def apply_provider_mutation(" in source


def test_oauth_flow_guard_is_not_a_replacement_for_existing_mcp_sdk_oauth():
    source = (ROOT / "modules" / "core" / "integrations" / "luna_oauth.py").read_text(encoding="utf-8")
    assert "OAuthClientProvider(" in source
    guard = (ROOT / "modules" / "integration" / "oauth_flow_guard.py").read_text(encoding="utf-8")
    assert "does not perform HTTP requests or token exchange" in guard
    assert "code_challenge_method" in guard


def test_provider_lifecycle_never_auto_promotes_user_defined_manifest_during_install():
    source = (ROOT / "modules" / "integration" / "provider_lifecycle.py").read_text(encoding="utf-8")
    install = _block(source, "def prepare_install(", "def prepare_update(")
    assert "trust=ProviderTrust.USER_DEFINED" in install
    assert "enabled=False" in install
    assert "prepare_review" in source


def test_connection_diagnostics_service_is_exposed_by_control_plane():
    source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "ConnectionDiagnostics(" in source
    assert "def run_diagnostics(" in source
    assert "def compare_diagnostics(" in source
    assert "def export_diagnostics(" in source


def test_diagnostics_are_read_only_and_do_not_invoke_provider_probes():
    source = (ROOT / "modules" / "integration" / "connection_diagnostics.py").read_text(encoding="utf-8")
    assert "def run(" in source
    assert "health_check(" not in source
    assert "connect_mcp_oauth(" not in source
    assert "revoke(" not in source
    assert "token_ref" not in source


def test_diagnostic_report_filters_out_personal_account_fields():
    source = (ROOT / "modules" / "integration" / "connection_diagnostics.py").read_text(encoding="utf-8")
    assert "_fingerprint(" in source
    assert "resource_fingerprint" in source
    assert "account" not in source[source.index("class DiagnosticFinding"):source.index("class DiagnosticSummary")]


def test_policy_profile_manager_is_composed_with_control_plane():
    source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "ConnectionPolicyProfileManager(" in source
    assert "def evaluate_action_with_profile(" in source
    assert "def evaluate_oauth_scopes_with_profile(" in source
    assert "def apply_policy_profile_change(" in source
    assert "def export_policy_profiles(" in source


def test_profile_policy_keeps_execution_gate_as_a_separate_requirement():
    source = (ROOT / "modules" / "integration" / "integration_policy_profiles.py").read_text(encoding="utf-8")
    assert "require_central_approval" in source
    assert "require_approval_for_write" in source
    assert "require_approval_for_destructive" in source
    assert "begin_action(" not in source


def test_named_policy_profiles_are_available_on_the_control_plane():
    source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "ConnectionPolicyProfileManager(" in source
    assert "def active_policy_profile(" in source
    assert "def prepare_policy_profile_activation(" in source
    assert "def apply_policy_profile_change(" in source
    assert "def evaluate_action_with_profile(" in source


def test_policy_profile_evaluation_does_not_replace_scope_or_execution_guards():
    source = (ROOT / "modules" / "integration" / "integration_policy_profiles.py").read_text(encoding="utf-8")
    assert "advisory preflight" in source
    assert "require_central_approval" in source
    assert "require_approval_for_destructive" in source
    assert "ConnectionScopePolicy" in source


def test_policy_profile_store_is_wired_into_desktop_control_plane():
    assert "ConnectionPolicyProfileStore(" in MAIN
    assert "integration_policy_profiles.json" in MAIN
    assert "policy_profile_store=APP_POLICY_PROFILE_STORE" in MAIN
    assert "require_policy_profile_persistence=True" in MAIN
    source = (ROOT / "modules" / "integration" / "connection_control_plane.py").read_text(encoding="utf-8")
    assert "ConnectionPolicyProfileStore" in source
    assert "self.policy_profile_store.load_or_create" in source


def test_policy_profile_persistence_is_atomic_and_stale_writes_are_rejected():
    source = (ROOT / "modules" / "integration" / "integration_policy_profile_store.py").read_text(encoding="utf-8")
    assert "os.replace" in source
    assert "path_lock" in source
    assert "expected_digest" in source
    assert "has_reparse_component" in source
    assert "changed since it was read" in source


def test_policy_profile_catalog_is_persisted_and_required_in_desktop_main():
    assert "ConnectionPolicyProfileStore(" in MAIN
    assert "integration_policy_profiles.json" in MAIN
    assert "policy_profile_store=APP_POLICY_PROFILE_STORE" in MAIN
    assert "require_policy_profile_persistence=True" in MAIN


def test_connection_diagnostics_inspects_policy_profile_store_drift_without_mutating_it():
    source = (ROOT / "modules" / "integration" / "connection_diagnostics.py").read_text(encoding="utf-8")
    assert "def _profile_diagnostics(" in source
    assert "policy_profile_memory_disk_drift" in source
    assert "policy_profile_store_unreadable" in source
    assert "load_into(" not in source
    assert "save(" not in source
