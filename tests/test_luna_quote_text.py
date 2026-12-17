"""اختبارات luna_quote_text — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_quote_text import (
        attribution_line,
        indent_block,
        nested_quotes_level,
        outdent_block,
        quote_block,
        quote_of_the_day,
        strip_quotes,
        wrap_in_quotes,
)


def test_quote_block():
        out = quote_block("سطر أول\nسطر ثانٍ")
        assert out.startswith("> سطر أول")
        assert "\n> سطر ثانٍ" in out


def test_quote_block_with_author():
        out = quote_block("نص", author="كاتب")
        assert out.endswith("> — كاتب")


def test_wrap_in_quotes():
        assert wrap_in_quotes("hi") == '"hi"'
        assert wrap_in_quotes("hi", mark="'") == "'hi'"


def test_strip_quotes():
        assert strip_quotes('"hello"') == "hello"
        assert strip_quotes("'x'") == "x"
        assert strip_quotes("plain") == "plain"


def test_nested_quotes_level():
        assert nested_quotes_level('a "b" c') == 1
        assert nested_quotes_level("no quotes") == 0


def test_attribution_line():
        assert attribution_line("علي") == "— علي"
        assert attribution_line("علي", "كتاب") == "— علي، كتاب"


def test_indent_outdent():
        block = indent_block("a\nb")
        assert block == "    a\n    b"
        assert outdent_block(block) == "a\nb"


def test_quote_of_the_day():
        quotes = ["q1", "q2", "q3"]
        assert quote_of_the_day(quotes) == "q1"
        assert quote_of_the_day(quotes, seed=4) == "q2"


def test_quote_of_the_day_empty():
        try:
                quote_of_the_day([])
                assert False, "expected ValueError"
        except ValueError:
                pass
