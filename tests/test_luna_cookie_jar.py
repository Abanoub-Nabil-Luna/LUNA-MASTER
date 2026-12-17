"""اختبارات luna_cookie_jar — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cookie_jar import (
    domain_matches,
    format_cookie_header,
    format_set_cookie,
    header_for_request,
    is_expired,
    jar_add,
    jar_for_request,
    jar_purge_expired,
    parse_set_cookie,
    path_matches,
)


def test_parse_basic():
    cookie = parse_set_cookie("session=abc123")
    assert cookie["name"] == "session"
    assert cookie["value"] == "abc123"
    assert cookie["path"] == "/"


def test_parse_full():
    cookie = parse_set_cookie("id=7; Domain=.example.com; Path=/app; Max-Age=3600; Secure; HttpOnly")
    assert cookie["domain"] == "example.com"
    assert cookie["path"] == "/app"
    assert cookie["max_age"] == 3600
    assert cookie["secure"] is True
    assert cookie["http_only"] is True


def test_parse_invalid():
    for bad in ["", "novalue"]:
        try:
            parse_set_cookie(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_format_cookie_header():
    assert format_cookie_header([{"name": "a", "value": "1"}, {"name": "b", "value": "2"}]) == "a=1; b=2"
    assert format_cookie_header({"x": "9"}) == "x=9"


def test_format_set_cookie_roundtrip():
    cookie = parse_set_cookie("k=v; Domain=ex.com; Path=/p; Max-Age=60; Secure")
    rebuilt = format_set_cookie(cookie)
    parsed_again = parse_set_cookie(rebuilt)
    assert parsed_again["domain"] == "ex.com"
    assert parsed_again["max_age"] == 60
    assert parsed_again["secure"] is True


def test_is_expired():
    assert is_expired({"max_age": 0}) is True
    assert is_expired({"max_age": -5}) is True
    assert is_expired({"max_age": 100, "_created": 0}, now=50) is False
    assert is_expired({"max_age": 100, "_created": 0}, now=150) is True
    assert is_expired({}) is False


def test_domain_matches():
    cookie = {"domain": "example.com"}
    assert domain_matches(cookie, "example.com") is True
    assert domain_matches(cookie, "api.example.com") is True
    assert domain_matches(cookie, "notexample.com") is False
    assert domain_matches({"domain": ""}, "anything") is True


def test_path_matches():
    assert path_matches({"path": "/app"}, "/app/page") is True
    assert path_matches({"path": "/app"}, "/application") is False
    assert path_matches({"path": "/"}, "/anything") is True


def test_jar_add_and_request():
    jar = {}
    jar = jar_add(jar, {"name": "sid", "value": "1", "domain": "ex.com", "path": "/"}, now=0)
    jar = jar_add(jar, {"name": "other", "value": "2", "domain": "other.io", "path": "/"}, now=0)
    header = header_for_request(jar, "ex.com", "/", now=10)
    assert header == "sid=1"


def test_jar_path_priority():
    jar = {}
    jar = jar_add(jar, {"name": "general", "value": "g", "domain": "ex.com", "path": "/"}, now=0)
    jar = jar_add(jar, {"name": "specific", "value": "s", "domain": "ex.com", "path": "/app"}, now=0)
    header = header_for_request(jar, "ex.com", "/app/x", now=10)
    assert header.index("specific") < header.index("general")


def test_jar_purge_expired():
    jar = {}
    jar = jar_add(jar, {"name": "live", "value": "1", "domain": "x.io", "path": "/", "max_age": 100}, now=0)
    jar = jar_add(jar, {"name": "dead", "value": "2", "domain": "x.io", "path": "/", "max_age": 10}, now=0)
    cleaned = jar_purge_expired(jar, now=50)
    assert len(cleaned) == 1
    assert cleaned[list(cleaned)[0]]["name"] == "live"
