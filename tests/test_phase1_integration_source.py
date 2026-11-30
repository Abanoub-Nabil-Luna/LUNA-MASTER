from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
ROUTER = (Path(__file__).resolve().parents[1] / 'modules' / 'core' / 'lok_model_router.py').read_text(encoding='utf-8')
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
