from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
# دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
for _extracted_ui in ('study_menu', 'feature_centers', 'integrations_center', 'semantic_memory_page'):
    SRC = SRC + '\n' + (Path(__file__).resolve().parents[1] / 'modules' / 'ui' / (_extracted_ui + '.py')).read_text(encoding='utf-8')
ROUTER = (Path(__file__).resolve().parents[1] / 'modules' / 'core' / 'providers' / 'lok_model_router.py').read_text(encoding='utf-8')
MEDIA = (Path(__file__).resolve().parents[1] / 'modules' / 'study' / 'loky_media_study_tools.py').read_text(encoding='utf-8')


def test_current_groq_model_and_gemini_model_are_configured():
    assert '"groq": ("openai/gpt-oss-20b"' in ROUTER
    assert '"gemini": ("gemini-3.8-flash"' in ROUTER
    assert 'MODEL_ROUTER.complete_with_info' in SRC


def test_chat_provider_selector_is_persistent_and_wired():
    assert "provider_selector = QToolButton()" in SRC
    assert "select_chat_provider(p)" in SRC
    assert "PROVIDER_SELECTION_PATH" in SRC
    assert "provider_selector.setEnabled(not busy)" in SRC


def test_image_generation_uses_current_gemini_image_models_and_fallback():
    assert '"gemini-3.1-flash-image"' in MEDIA
    assert '"gemini-3-pro-image"' in MEDIA
    assert 'LOKY_FREE_IMAGE_FALLBACK", "1"' in MEDIA
    assert '"responseModalities": ["TEXT", "IMAGE"]' in MEDIA


def test_all_model_calls_have_central_privacy_aware_wrappers():
    assert "def _luna_allow_cloud()" in SRC
    assert "def _luna_model_complete(" in SRC
    assert "def _luna_model_complete_with_info(" in SRC
    assert "kwargs['allow_cloud'] = _luna_allow_cloud()" in SRC


def test_network_and_browser_permissions_are_denied_in_private_mode():
    assert 'permission in {"network", "browser"} and not _luna_allow_cloud()' in SRC


def test_manual_integration_center_tests_are_blocked_in_private_mode():
    assert "وضع الخصوصية الخاص يمنع اختبار اتصالات GitHub وGoogle Calendar وMCP." in SRC
    assert "test_button.setEnabled(item['state'] == 'ready' and _luna_allow_cloud())" in SRC


def test_private_semantic_memory_embedding_wrapper_is_installed():
    assert "PrivacyAwareEmbedder(_RAW_MEMORY_EMBEDDER, allow_cloud=_luna_allow_cloud)" in SRC
