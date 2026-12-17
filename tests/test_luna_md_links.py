"""اختبارات luna_md_links — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_md_links import (
    autolinks,
    bare_urls,
    extract_all,
    extract_inline,
    extract_reference_defs,
    images,
    link_count,
    links,
    rewrite_links,
    validate_no_broken_refs,
)


def test_inline_links():
    found = extract_inline("[GitHub](https://github.com)")
    assert found == [("GitHub", "https://github.com", False)]


def test_inline_images():
    found = extract_inline("![alt text](img.png)")
    assert found == [("alt text", "img.png", True)]


def test_links_vs_images_split():
    text = "[a](u1) ![b](u2) [c](u3)"
    assert links(text) == ["u1", "u3"]
    assert images(text) == ["u2"]


def test_link_with_title_ignored_tail():
    found = extract_inline('[t](https://x.com "title")')
    assert found[0][1] == "https://x.com"


def test_nested_parens_url():
    found = extract_inline("[w](https://x.com/a_(b))")
    assert found[0][1] == "https://x.com/a_(b)"


def test_reference_defs():
    text = "See [docs][d1] and [site].\n\n[d1]: https://docs.example\n[site]: https://site.example\n"
    defs = extract_reference_defs(text)
    assert defs == {"d1": "https://docs.example", "site": "https://site.example"}


def test_extract_all_resolves_refs():
    text = "Go [here][d1] or [direct](https://y.com).\n\n[d1]: https://d1.example\n"
    all_links = extract_all(text)
    assert ("here", "https://d1.example", False) in all_links
    assert ("direct", "https://y.com", False) in all_links


def test_reference_image():
    text = "![logo][lg]\n\n[lg]: /static/logo.png\n"
    assert images(text) == ["/static/logo.png"]


def test_autolinks():
    assert autolinks("Visit <https://auto.example> now") == ["https://auto.example"]
    assert autolinks("none here") == []


def test_bare_urls():
    assert bare_urls("go to https://bare.example/path, now") == ["https://bare.example/path"]
    assert bare_urls("<https://wrapped.example>") == []


def test_rewrite_links():
    text = "see [a](/old) and ![b](/old.png)"
    out = rewrite_links(text, lambda u: u.replace("/old", "/new"))
    assert "[a](/new)" in out
    assert "![b](/new.png)" in out


def test_link_count():
    assert link_count("[a](1) ![b](2) [c][r]") >= 2


def test_validate_no_broken_refs():
    text = "[ok][d] and [broken][zz]\n\n[d]: https://x\n"
    assert validate_no_broken_refs(text) == ["zz"]
    assert validate_no_broken_refs("[fine][d]\n\n[d]: https://x\n") == []


def test_no_links():
    assert extract_all("نص عادي بلا روابط") == []
