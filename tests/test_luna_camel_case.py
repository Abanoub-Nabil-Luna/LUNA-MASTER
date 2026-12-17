"""اختبارات luna_camel_case — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_camel_case import (
    detect_style,
    to_camel,
    to_constant,
    to_kebab,
    to_pascal,
    to_snake,
    to_title_arabic_aware,
    words_of,
)


def test_words_from_snake():
    assert words_of("hello_world_x") == ["hello", "world", "x"]


def test_words_from_camel():
    assert words_of("helloWorld") == ["hello", "world"]


def test_words_from_pascal():
    assert words_of("HelloWorld") == ["hello", "world"]


def test_words_from_kebab():
    assert words_of("hello-world") == ["hello", "world"]


def test_words_acronym():
    assert words_of("parseHTTPResponse") == ["parse", "http", "response"]


def test_to_snake():
    assert to_snake("HelloWorld") == "hello_world"


def test_to_kebab():
    assert to_kebab("helloWorld") == "hello-world"


def test_to_camel():
    assert to_camel("hello_world") == "helloWorld"
    assert to_camel("") == ""


def test_to_pascal():
    assert to_pascal("hello world") == "HelloWorld"


def test_to_constant():
    assert to_constant("hello world") == "HELLO_WORLD"


def test_title_arabic_aware():
    assert to_title_arabic_aware("hello عالم bye") == "Hello عالم Bye"


def test_detect_style():
    assert detect_style("a_b") == "snake"
    assert detect_style("aB") == "camel"
    assert detect_style("AB") == "pascal"
    assert detect_style("a-b") == "kebab"
    assert detect_style("a b") == "spaced"
    assert detect_style("A_B") == "constant"
