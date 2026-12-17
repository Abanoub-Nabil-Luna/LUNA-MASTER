"""اختبارات luna_markdown_links — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_markdown_links import (
    all_urls,
    anchor_of,
    autolink_urls,
    count_images,
    count_links,
    extract_inline,
    extract_reference_defs,
    is_external,
    is_internal_anchor,
    make_image,
    make_link,
    make_reference_def,
    rewrite_relative,
)


DOC = """
شاهد [الدليل](https://ex.com/guide "العنوان") والصورة ![شعار](/img/logo.png).
تفاصيل في [القسم](#intro) وقائمة [مراجع][ref1].
[ref1]: https://docs.ex.com/full
"""


def test_extract_inline():
    links = extract_inline(DOC)
    assert len(links) == 3
    assert links[0]["text"] == "الدليل"
    assert links[0]["url"] == "https://ex.com/guide"
    assert links[0]["title"] == "العنوان"
    assert links[1]["image"] is True
    assert links[2]["url"] == "#intro"


def test_extract_reference_defs():
    refs = extract_reference_defs(DOC)
    assert len(refs) == 1
    assert refs[0]["id"] == "ref1"
    assert refs[0]["url"] == "https://docs.ex.com/full"


def test_all_urls_unique_order():
    urls = all_urls("[a](/x) [b](/x) [c](/y)")
    assert urls == ["/x", "/y"]


def test_is_external_and_anchor():
    assert is_external("https://x.io") is True
    assert is_external("/local") is False
    assert is_internal_anchor("#top") is True
    assert is_internal_anchor("https://x.io") is False


def test_anchor_of():
    assert anchor_of("/p#sec-2") == "sec-2"
    assert anchor_of("/p") == ""
    assert anchor_of("#only") == "only"


def test_make_link():
    assert make_link("نص", "/u") == "[نص](/u)"
    assert make_link("نص", "/u", "t") == "[نص](/u \"t\")"
    assert make_link("[غريب]", "/u") == "[غريب](/u)".replace("[غريب]", "[غريب]")


def test_make_image_and_ref():
    assert make_image("alt", "/i.png") == "![alt](/i.png)"
    assert make_reference_def("r", "/u") == "[r]: /u"


def test_autolink_urls():
    out = autolink_urls("زر https://a.io ثم http://b.io/x")
    assert out == ["https://a.io", "http://b.io/x"]


def test_rewrite_relative():
    out = rewrite_relative("[دليل](docs/a.md) و[خارجي](https://e.io)", "https://base.io")
    assert "https://base.io/docs/a.md" in out
    assert "https://e.io" in out


def test_rewrite_keeps_anchor():
    out = rewrite_relative("[قسم](#x)", "https://base.io")
    assert "(#x)" in out


def test_counts():
    assert count_links(DOC) == 2
    assert count_images(DOC) == 1


def test_empty_doc():
    assert extract_inline("") == []
    assert all_urls("") == []
    assert count_links("") == 0
