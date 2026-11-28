"""Regression tests for natural-language image command routing."""
from pathlib import Path

import pytest

from loky_media_study_tools import parse_image_request


@pytest.mark.parametrize(
    ("phrase", "expected"),
    [
        ("ابعتلي صورة شاملة للمجموعة الشمسية", (1, "شاملة للمجموعة الشمسية")),
        ("ممكن تبعتلي صورة شاملة للمجموعة الشمسية؟", (1, "شاملة للمجموعة الشمسية")),
        ("عايزك تبعتلي صورة للمجموعة الشمسية", (1, "للمجموعة الشمسية")),
        ("وريني صورة للمجموعة الشمسية", (1, "للمجموعة الشمسية")),
        ("هات صورة للمجموعة الشمسية", (1, "للمجموعة الشمسية")),
        ("أرسل لي صورة عن المجموعة الشمسية", (1, "المجموعة الشمسية")),
        ("ارسملي صورة طائر", (1, "طائر")),
        ("صمم صورة لعبة", (1, "لعبة")),
        ("ممكن تعمل 3 صور لمدينة مستقبلية", (3, "لمدينة مستقبلية")),
        ("please send me an image of the solar system", (1, "the solar system")),
        ("generate an image of the solar system", (1, "the solar system")),
    ],
)
def test_image_intent_phrases_are_parsed(phrase, expected):
    assert parse_image_request(phrase) == expected


def test_explicit_request_without_description_stays_in_image_flow():
    assert parse_image_request("ابعتلي صورة") == (1, "")


@pytest.mark.parametrize(
    "message",
    [
        "ممكن تشرحلي قانون نيوتن؟",
        "عايزك تشرحلي الصورة دي",
        "ايه الفرق بين صورة PNG وJPG؟",
        "حلل الصورة اللي ارفقتها",
    ],
)
def test_non_generation_messages_do_not_become_image_requests(message):
    assert parse_image_request(message) is None


def test_chat_dispatch_routes_parsed_image_request_to_media_worker():
    source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
    handler = source.split("def handle_media_study_command(message):", 1)[1].split("\ndef ", 1)[0]
    assert "parsed_image = parse_image_request(text)" in handler
    assert "if parsed_image is not None:" in handler
    assert "_launch_media_study('image', {'prompt': image_prompt, 'count': image_count})" in handler
    assert "اكتب وصف الصورة" in handler
