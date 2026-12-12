"""Tests for explicit image-intent routing and image provider integration."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from loky_media_study_tools import MediaStudyTools, parse_image_generation_request


def test_common_egyptian_arabic_image_requests_route_to_image_tool():
    examples = {
        "ابعتلي صورة شاملة للمجموعة الشمسية": "شاملة للمجموعة الشمسية",
        "عايز صورة لقطة على القمر": "لقطة على القمر",
        "هات 3 صور لمدينة مستقبلية": "لمدينة مستقبلية",
        "وريني صورة للمريخ": "للمريخ",
        "ارسملي قطة كرتونية": "قطة كرتونية",
        "عايزك تعمل صورة لوجو أسود وذهبي": "لوجو أسود وذهبي",
        "ممكن تبعتلي صورة عن الفضاء": "الفضاء",
        "ممكن صورة للمجموعة الشمسية": "للمجموعة الشمسية",
        "صورة شاملة للمجموعة الشمسية": "شاملة للمجموعة الشمسية",
        "هل يمكنك إنشاء صورة لغلاف كتاب": "لغلاف كتاب",
        "ابعتلي صوره عن الفضاء": "الفضاء",
    }
    for message, expected_prompt in examples.items():
        parsed = parse_image_generation_request(message)
        assert parsed is not None, message
        assert parsed["prompt"] == expected_prompt, message


def test_english_image_requests_route_to_image_tool():
    assert parse_image_generation_request("send me an image of a cat")["prompt"] == "a cat"
    assert parse_image_generation_request("create an image of a solar system")["prompt"] == "a solar system"
    assert parse_image_generation_request("can you make me a picture of a robot")["prompt"] == "a robot"


def test_explicit_image_count_is_parsed_and_limited_to_four():
    assert parse_image_generation_request("هات 3 صور لقطة") == {"prompt": "لقطة", "count": 3}
    assert parse_image_generation_request("اعمل 9 صور لشعار") == {"prompt": "لشعار", "count": 4}
    assert parse_image_generation_request("هات 3-4 صور لمدينة") == {"prompt": "لمدينة", "count": 4}


def test_questions_and_unrelated_text_do_not_trigger_image_generation():
    for message in (
        "ازاي اعمل صورة في كانفا؟",
        "هل تقدر تولد صور؟",
        "اشرحلي قانون نيوتن",
        "كيف تعمل نماذج توليد الصور؟",
    ):
        assert parse_image_generation_request(message) is None, message


def test_openai_multiple_image_generation_and_gallery_are_saved(tmp_path, monkeypatch):
    import base64
    from io import BytesIO
    from PIL import Image

    image_buffer = BytesIO()
    Image.effect_noise((256, 256), 70).convert("RGB").save(image_buffer, format="PNG")
    encoded = base64.b64encode(image_buffer.getvalue()).decode("ascii")

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "openai")
    tools = MediaStudyTools(tmp_path)

    def fake_post(url, body, headers):
        assert url.endswith("/v1/images/generations")
        assert body["n"] == 3
        assert body["prompt"] == "A test landscape"
        return {"data": [{"b64_json": encoded} for _ in range(3)]}

    tools._post_json = fake_post
    generated = tools.generate_images("A test landscape", count=3)
    assert len(generated) == 3
    assert all(path.is_file() for path in generated)
    gallery = tools.list_gallery(5)
    assert len(gallery) == 3
    assert all(row["prompt"] == "A test landscape" for row in gallery)


def test_send_pipeline_routes_image_intent_before_normal_text_model():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    WORKERS_SRC = (Path(__file__).resolve().parents[1] / 'modules' / 'workers' / 'background.py').read_text(encoding='utf-8')
    router_pos = source.index("if handle_media_study_command(message):")
    generic_web_pos = source.index("web_command = WEB.parse_command(message)", router_pos)
    assert "parse_image_generation_request(text)" in source
    assert "generate_images(prompt" in WORKERS_SRC
    assert router_pos < generic_web_pos
