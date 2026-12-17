"""اختبارات luna_env_loader — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_env_loader import (
    dump_env_text,
    get_bool,
    get_float,
    get_int,
    get_str,
    load_env_text,
    mask_secrets,
    merge_env,
)


def test_basic_parsing():
    env = load_env_text("HOST=localhost\nPORT=8080\n")
    assert env == {"HOST": "localhost", "PORT": "8080"}


def test_comments_and_blank_lines():
    text = "# تعليق علوي\n\n  \nKEY=value # تعليق سطري\n# سطر معلق\n"
    env = load_env_text(text)
    assert env == {"KEY": "value"}


def test_export_prefix_stripped():
    env = load_env_text("export TOKEN=abc123\nexport  SPACED=1\n")
    assert env == {"TOKEN": "abc123", "SPACED": "1"}


def test_single_quotes_no_escapes():
    env = load_env_text("RAW=a\\nb\n")
    assert env["RAW"] == "a\\nb"


def test_double_quotes_unescape():
    env = load_env_text('MSG="line1\\nline2\\tEND"\n')
    assert env["MSG"] == "line1\nline2\tEND"


def test_double_quotes_escapes_quotes_and_backslash():
    env = load_env_text('PATH_ESC="C:\\\\dir\\\\file"\nQ="say \\"hi\\""\n')
    assert env["PATH_ESC"] == "C:\\dir\\file"
    assert env["Q"] == 'say "hi"'


def test_inline_comment_requires_space_outside_quotes():
    env = load_env_text("A=1#nospace\nB=2 # with space\nC=\"3 # kept\"\n")
    assert env["A"] == "1#nospace"
    assert env["B"] == "2"
    assert env["C"] == "3 # kept"


def test_empty_value_and_missing_value():
    env = load_env_text("EMPTY=\nNOEQ_IGNORED\nALSO=\n")
    assert env["EMPTY"] == ""
    assert env["ALSO"] == ""
    assert "NOEQ_IGNORED" not in env


def test_duplicate_last_wins():
    env = load_env_text("K=first\nK=second\n")
    assert env["K"] == "second"


def test_invalid_keys_skipped():
    env = load_env_text("BAD KEY=x\n=x\nGOOD=1\n")
    assert env == {"GOOD": "1"}


def test_crlf_handled():
    env = load_env_text("A=1\r\nB=2\r\n")
    assert env == {"A": "1", "B": "2"}


def test_getters():
    env = load_env_text("N=42\nH=0x10\nF=3.5\nT=yes\nF2=off\nX=notanumber\n")
    assert get_int(env, "N") == 42
    assert get_int(env, "H") == 16
    assert get_int(env, "missing", 7) == 7
    assert get_int(env, "X", -1) == -1
    assert get_float(env, "F") == 3.5
    assert get_bool(env, "T") is True
    assert get_bool(env, "F2") is False
    assert get_bool(env, "X") is False
    assert get_str(env, "missing", "dflt") == "dflt"


def test_merge_env_precedence():
    base = {"A": "1", "B": "2"}
    override = {"B": "3", "C": "4"}
    merged = merge_env(base, override)
    assert merged == {"A": "1", "B": "3", "C": "4"}
    assert base == {"A": "1", "B": "2"}


def test_mask_secrets():
    env = {"USER": "omar", "PASSWORD": "s3cret"}
    masked = mask_secrets(env, ["PASSWORD"])
    assert masked["PASSWORD"] == "******"
    assert masked["USER"] == "omar"
    assert env["PASSWORD"] == "s3cret"


def test_dump_round_trip():
    env = {"A": "plain", "B": 'q"uote', "C": "back\\slash", "D": "multi\nline"}
    text = dump_env_text(env)
    assert load_env_text(text) == env


def test_dump_empty():
    assert dump_env_text({}) == ""


def test_unicode_values():
    env = load_env_text("NAME=أحمد\nCITY=القاهرة\n")
    assert env["NAME"] == "أحمد"
    assert env["CITY"] == "القاهرة"


def test_empty_text():
    assert load_env_text("") == {}
    assert load_env_text(None) == {}
