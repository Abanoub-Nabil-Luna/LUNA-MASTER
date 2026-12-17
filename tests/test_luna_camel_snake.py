"""اختبارات luna_camel_snake — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_camel_snake import (
    detect_case,
    to_camel,
    to_constant,
    to_kebab,
    to_pascal,
    to_snake,
)


def test_snake():
    assert to_snake("helloWorld") == "hello_world"
    assert to_snake("Hello World") == "hello_world"
    assert to_snake("kebab-case") == "kebab_case"
    assert to_snake("") == ""


def test_kebab():
    assert to_kebab("helloWorld") == "hello-world"
    assert to_kebab("Some Text") == "some-text"


def test_camel():
    assert to_camel("hello world") == "helloWorld"
    assert to_camel("snake_case_text") == "snakeCaseText"
    assert to_camel("") == ""


def test_pascal():
    assert to_pascal("hello world") == "HelloWorld"
    assert to_pascal("multi PART name") == "MultiPartName"


def test_constant():
    assert to_constant("hello world") == "HELLO_WORLD"
    assert to_constant("camelCase") == "CAMEL_CASE"


def test_detect():
    assert detect_case("hello-world") == "kebab"
    assert detect_case("hello_world") == "snake"
    assert detect_case("HELLO_WORLD") == "constant"
    assert detect_case("HelloWorld") == "pascal"
    assert detect_case("helloWorld") == "camel"
    assert detect_case("") == "unknown"
