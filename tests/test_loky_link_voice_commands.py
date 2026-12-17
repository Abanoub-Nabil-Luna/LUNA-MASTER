# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لمحلل الأوامر الصوتية."""
import pytest

from modules.core.loky_link_voice_commands import (
    help_text, is_uncertain, parse_command,
)


def test_send_with_target():
    out = parse_command("أرسل رسالة إلى أحمد")
    assert out == ("send", "احمد")
    # همزة ممدودة ومكتوبة بلا همزة تُقبل
    assert parse_command("ارسل رسالة الى سارة") == ("send", "ساره")


def test_search_command():
    assert parse_command("ابحث عن فاتورة الكهرباء") == ("search", "فاتوره الكهرباء")
    assert parse_command("بحث سفر") == ("search", "سفر")


def test_open_command():
    assert parse_command("افتح محادثة العمل") == ("open", "محادثه العمل")
    assert parse_command("فتح عائلة") == ("open", "عائله")


def test_attach_photo_command():
    assert parse_command("أرفق صورة") == ("attach", "")
    assert parse_command("ارفق صورة للتقرير") == ("attach", "للتقرير")


def test_unrecognized_returns_none():
    assert parse_command("امسح كل شيء") is None
    assert parse_command("") is None
    assert parse_command("أرسل") is None  # فعل بلا وسيطة


def test_uncertain_short_text():
    assert is_uncertain("ا") is True
    assert is_uncertain("ابحث عن كتب") is False


def test_help_lists_verbs():
    h = help_text()
    assert "أرسل" in h and "ابحث" in h and "افتح" in h and "أرفق" in h
