"""اختبارات luna_yaml_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_yaml_lite import get_yaml, parse_yaml

SIMPLE = """
name: Luna
version: 5
enabled: yes
ratio: 2.5
nothing: null
quoted: "a: b # c"
"""

NESTED = """
server:
  host: 127.0.0.1
  port: 8080
  tls:
    enabled: true
items:
  - one
  - two
  - three
"""

LIST_OF_MAPS = """
users:
  - name: Ahmed
    age: 30
  - name: Sara
    age: 25
"""


def test_simple_scalars():
    data = parse_yaml(SIMPLE)
    assert data["name"] == "Luna"
    assert data["version"] == 5
    assert data["enabled"] is True
    assert data["ratio"] == 2.5
    assert data["nothing"] is None


def test_comment_and_hash_in_quotes():
    data = parse_yaml(SIMPLE)
    assert data["quoted"] == "a: b # c"
    data2 = parse_yaml("a: 1 # تعليق\n")
    assert data2["a"] == 1


def test_nested_maps():
    data = parse_yaml(NESTED)
    assert data["server"]["host"] == "127.0.0.1"
    assert data["server"]["port"] == 8080
    assert data["server"]["tls"]["enabled"] is True


def test_simple_list():
    data = parse_yaml(NESTED)
    assert data["items"] == ["one", "two", "three"]


def test_list_of_maps():
    data = parse_yaml(LIST_OF_MAPS)
    assert data["users"][0] == {"name": "Ahmed", "age": 30}
    assert data["users"][1]["age"] == 25


def test_empty_and_null():
    assert parse_yaml("") == {}
    data = parse_yaml("k:\n")
    assert data["k"] is None


def test_top_level_list():
    data = parse_yaml("- a\n- b\n")
    assert data == ["a", "b"]


def test_invalid_int_stays_text():
    data = parse_yaml("code: 0042x\n")
    assert data["code"] == "0042x"


def test_underscore_numbers():
    data = parse_yaml("big: 1_000\n")
    assert data["big"] == 1000


def test_get_yaml_paths():
    data = parse_yaml(NESTED)
    assert get_yaml(data, "server.port") == 8080
    assert get_yaml(data, "items.1") == "two"
    assert get_yaml(data, "items.9", "dflt") == "dflt"
    assert get_yaml(data, "server.missing", 0) == 0


def test_users_index_access():
    data = parse_yaml(LIST_OF_MAPS)
    assert get_yaml(data, "users.0.name") == "Ahmed"
    assert get_yaml(data, "users.-1.name") == "Sara"
