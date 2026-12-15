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
