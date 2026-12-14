from pathlib import Path

from main_source import main_source as _main_source
SRC = _main_source()
ROUTER = (Path(__file__).resolve().parents[1] / 'modules' / 'core' / 'providers' / 'lok_model_router.py').read_text(encoding='utf-8')
MEDIA = (Path(__file__).resolve().parents[1] / 'modules' / 'study' / 'loky_media_study_tools.py').read_text(encoding='utf-8')


REGISTRY = (Path(__file__).resolve().parents[1] / 'modules' / 'core' / 'providers' / 'provider_registry.py').read_text(encoding='utf-8')


def test_current_groq_model_and_gemini_model_are_configured():
    # مصدر الحقيقة انتقل إلى سجل المزودين المشترك (provider_registry).
    assert '"openai/gpt-oss-20b", "https://api.groq.com/openai/v1"' in REGISTRY
    assert '"gemini-3.8-flash", "https://generativelanguage.googleapis.com/v1beta"' in REGISTRY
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
