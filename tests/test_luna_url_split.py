"""اختبارات luna_url_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_url_split import (
    build_url,
    effective_port,
    file_name,
    host_with_port,
    is_valid,
    join_path,
    split_url,
)


def test_simple_http():
    parts = split_url("http://example.com/path")
    assert parts["scheme"] == "http"
    assert parts["host"] == "example.com"
    assert parts["port"] is None
    assert parts["path"] == "/path"


def test_full_components():
    parts = split_url("https://user:pass@www.example.com:8443/a/b?q=1&x=2#top")
    assert parts["scheme"] == "https"
    assert parts["userinfo"] == "user:pass"
    assert parts["host"] == "www.example.com"
    assert parts["port"] == 8443
    assert parts["path"] == "/a/b"
    assert parts["query"] == "q=1&x=2"
    assert parts["fragment"] == "top"


def test_default_path_slash():
    parts = split_url("https://example.com")
    assert parts["path"] == "/"


def test_empty_raises():
    try:
        split_url("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_missing_host_raises():
    try:
        split_url("http://")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_invalid_port_raises():
    try:
        split_url("http://example.com:99999")
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        split_url("http://example.com:abc")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_empty_port_allowed():
    parts = split_url("http://example.com:/x")
    assert parts["port"] is None
    assert parts["path"] == "/x"


def test_is_valid():
    assert is_valid("https://ok.example/x") is True
    assert is_valid("") is False
    assert is_valid("http://") is False


def test_effective_port():
    assert effective_port(split_url("http://a.com/")) == 80
    assert effective_port(split_url("https://a.com/")) == 443
    assert effective_port(split_url("https://a.com:9000/")) == 9000
    assert effective_port(split_url("ftp://a.com/")) == 21


def test_host_with_port():
    assert host_with_port(split_url("http://a.com/")) == "a.com:80"
    assert host_with_port(split_url("https://a.com/x")) == "a.com:443"
    assert host_with_port(split_url("http://a.com:8080/")) == "a.com:8080"


def test_build_url_round_trip():
    original = "https://user:pw@host.example:8443/p/a?q=1#frag"
    parts = split_url(original)
    rebuilt = build_url(parts)
    assert split_url(rebuilt) == parts


def test_join_path():
    parts = split_url("https://api.example.com/v1")
    joined = join_path(parts, "users/42")
    assert joined["path"] == "/v1/users/42"
    assert build_url(joined).startswith("https://api.example.com/v1/users/42")


def test_file_name():
    assert file_name(split_url("https://x.com/a/b/file.pdf")) == "file.pdf"
    assert file_name(split_url("https://x.com/a/b/")) == "b"
    assert file_name(split_url("https://x.com/")) == ""
