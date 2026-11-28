"""End-to-end image generation/editing tests against a faked Gemini/OpenAI (no network)."""
import base64
import io
import json
import urllib.request

import pytest
from PIL import Image

import loky_media_study_tools as m
from loky_media_study_tools import MediaStudyError, MediaStudyTools


def _png(size=(128, 96), color=None):
    buf = io.BytesIO()
    if color:
        Image.new("RGB", size, color).save(buf, format="PNG")
    else:
        Image.effect_noise(size, 90).convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def _b64(data=None):
    return base64.b64encode(data or _png()).decode()


def _gem(b64=None, thought_first=True):
    parts = []
    if thought_first:
        parts.append({"thought": True, "inlineData": {"data": _b64(_png((8, 8)))}})
    parts.append({"inlineData": {"mimeType": "image/png", "data": b64 or _b64()}})
    return {"candidates": [{"content": {"parts": parts}, "finishReason": "STOP"}]}


@pytest.fixture
def env(monkeypatch):
    for k in ("GEMINI_API_KEY", "OPENAI_API_KEY", "LOKY_IMAGE_PROVIDER", "LOKY_FREE_IMAGE_FALLBACK",
              "LOKY_GEMINI_IMAGE_MODEL", "LOKY_OPENAI_IMAGE_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")   # V5: الافتراضي شغّال؛ الاختبارات بتقفله إلا لو بتختبره
    return monkeypatch


def mk(tmp_path, env, handler, gemini=True, openai=False):
    if gemini:
        env.setenv("GEMINI_API_KEY", "k")
    if openai:
        env.setenv("OPENAI_API_KEY", "o")
    t = MediaStudyTools(tmp_path, llm=None)
    t._post_json = handler
    return t


def E(code):
    return MediaStudyError(f"خدمة التوليد ردت برمز HTTP {code}: x")


# ---------------- generation ----------------
def test_generate_skips_retired_model_and_unsupported_config(tmp_path, env):
    calls = []

    def h(url, body, headers):
        cfg = body["generationConfig"]
        calls.append((url.split("models/")[1].split(":")[0], sorted(cfg)))
        if "gemini-3.1-flash-image:" in url and "imageConfig" in cfg:
            raise E(400)
        if "gemini-3.1-flash-image:" in url and "responseFormat" in cfg:
            raise E(400)
        return _gem()
    for _ in range(10):  # run repeatedly
        calls.clear()
        out = mk(tmp_path, env, h).generate_image("a red cube", enhance=False, aspect="16:9")
        with Image.open(out) as im:
            assert im.size == (128, 96)  # the real image, not the 8x8 "thought" preview
    assert calls[-1][0] == "gemini-3.1-flash-image"  # the plain config finally worked


def test_generate_next_model_after_404_and_429(tmp_path, env):
    seen = []

    def h(url, body, headers):
        seen.append(url)
        if "gemini-3.1-flash-image:" in url:
            raise E(404)
        if "gemini-3-pro-image:" in url:
            raise E(429)
        return _gem()
    out = mk(tmp_path, env, h).generate_image("a tree", enhance=False)
    assert out.is_file() and "gemini-3.1-flash-lite-image" in seen[-1]


def test_generate_base64_with_newlines_and_data_uri(tmp_path, env):
    raw = _b64()
    wrapped = "\n".join(raw[i:i + 76] for i in range(0, len(raw), 76))
    for payload in (wrapped, "data:image/png;base64," + raw, raw.rstrip("=")):
        out = mk(tmp_path, env, lambda u, b, h, p=payload: _gem(p, False)).generate_image("a moon", enhance=False)
        with Image.open(out) as im:
            im.load()


def test_generate_text_only_reply_reports_reason(tmp_path, env):
    reply = {"candidates": [{"finishReason": "SAFETY", "content": {"parts": [{"text": "I can't draw that"}]}}]}
    with pytest.raises(MediaStudyError) as ei:
        mk(tmp_path, env, lambda u, b, h: reply).generate_image("a moon", enhance=False)
    assert "SAFETY" in str(ei.value) or "can't draw" in str(ei.value)
    blocked = {"promptFeedback": {"blockReason": "PROHIBITED_CONTENT"}}
    with pytest.raises(MediaStudyError) as ei:
        mk(tmp_path, env, lambda u, b, h: blocked).generate_image("a moon", enhance=False)
    assert "PROHIBITED_CONTENT" in str(ei.value)


def test_generate_aspect_ratio_sent(tmp_path, env):
    got = []
    mk(tmp_path, env, lambda u, b, h: got.append(b["generationConfig"]) or _gem()).generate_image(
        "wide sea", enhance=False, aspect="9:16")
    assert got[0]["imageConfig"]["aspectRatio"] == "9:16"


def test_generate_openai_model_fallback(tmp_path, env):
    seen = []

    def h(url, body, headers):
        seen.append(body["model"])
        if body["model"] in ("gpt-image-2.5-flare", "gpt-image-2"):
            raise E(404)
        return {"data": [{"b64_json": _b64()}]}
    out = mk(tmp_path, env, h, gemini=False, openai=True).generate_image("a cat", enhance=False)
    assert out.is_file() and seen == ["gpt-image-2.5-flare", "gpt-image-2", "gpt-image-1.5"]


def test_generate_gemini_quota_then_openai(tmp_path, env):
    def h(url, body, headers):
        if "generativelanguage" in url:
            raise E(429)
        return {"data": [{"b64_json": _b64()}]}
    t = mk(tmp_path, env, h, openai=True)
    assert t.generate_image("a cat", enhance=False).is_file()
    assert t._ledger_rows()[-1]["vendor"] == "openai"


def test_generate_quota_error_mentions_billing_and_free_option(tmp_path, env):
    def h(url, body, headers):
        raise E(429)
    with pytest.raises(MediaStudyError) as ei:
        mk(tmp_path, env, h).generate_image("a cat", enhance=False)
    msg = str(ei.value)
    assert "429" in msg and "LOKY_FREE_IMAGE_FALLBACK=1" in msg


def test_generate_server_overload_tries_next_model(tmp_path, env):
    def h(url, body, headers):
        if "gemini-3.1-flash-image:" in url:
            raise E(503)
        return _gem()
    assert mk(tmp_path, env, h).generate_image("a cat", enhance=False).is_file()


def test_generate_network_error_is_clean(tmp_path, env):
    def h(url, body, headers):
        raise MediaStudyError("تعذر الاتصال بخدمة التوليد (URLError).")
    with pytest.raises(MediaStudyError) as ei:
        mk(tmp_path, env, h).generate_image("a cat", enhance=False)
    assert "تعذر" in str(ei.value)


def test_generate_free_fallback_when_enabled(tmp_path, env):
    env.setenv("LOKY_FREE_IMAGE_FALLBACK", "1")

    class R:
        headers = {"Content-Type": "image/jpeg"}
        def read(self, n=-1): return _png((64, 64))
        def __enter__(self): return self
        def __exit__(self, *a): return False
    env.setattr(urllib.request, "urlopen", lambda req, timeout=0: R())
    env.setattr(MediaStudyTools, "_poll_last", 0.0)

    def h(url, body, headers):
        raise E(429)
    t = mk(tmp_path, env, h)
    assert t.generate_image("a cat", enhance=False).is_file()
    assert t._ledger_rows()[-1]["vendor"] == "pollinations"


def test_variants_record_errors(tmp_path, env):
    n = [0]

    def h(url, body, headers):
        n[0] += 1
        if "Different lighting" in body["contents"][0]["parts"][0]["text"]:
            raise E(500)
        return _gem()
    t = mk(tmp_path, env, h)
    paths, errs = t.generate_variants("a hill", n=3)
    assert len(paths) == 2 and len(errs) == 1 and t.last_image_errors == errs


# ---------------- editing: cloud ----------------
def test_edit_gemini_sends_source_and_returns_real_image(tmp_path, env):
    src = tmp_path / "s.png"; src.write_bytes(_png((200, 100), "red"))
    seen = {}

    def h(url, body, headers):
        parts = body["contents"][0]["parts"]
        seen["inline"] = parts[1]["inlineData"]
        return _gem(_b64(_png((200, 100), "blue")))
    t = mk(tmp_path, env, h)
    for _ in range(10):
        out = t.edit_image(src, "لوّن الصورة بالأزرق")
        with Image.open(out) as im:
            assert im.getpixel((5, 5)) == (0, 0, 255)
    assert seen["inline"]["mimeType"] == "image/jpeg" and base64.b64decode(seen["inline"]["data"])
    assert t._ledger_rows()[-1]["vendor"] == "gemini"
    assert t.last_edit_note == ""


def test_edit_transparent_png_keeps_alpha_and_palette_png_ok(tmp_path, env):
    rgba = tmp_path / "a.png"; Image.new("RGBA", (40, 40), (255, 0, 0, 0)).save(rgba)
    pal = tmp_path / "p.png"; Image.new("P", (40, 40)).save(pal)
    mimes = []
    t = mk(tmp_path, env, lambda u, b, h: mimes.append(b["contents"][0]["parts"][1]["inlineData"]["mimeType"]) or _gem())
    t.edit_image(rgba, "شيل الخلفية تماما")
    t.edit_image(pal, "غيّر اللون للأحمر")
    assert mimes == ["image/png", "image/jpeg"]


def test_edit_openai_multipart(tmp_path, env):
    src = tmp_path / "s.jpg"; Image.new("RGB", (60, 40), "green").save(src)
    cap = {}

    class R:
        def __init__(self, body): self.b = body
        def read(self, n=-1): return self.b
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def fake_urlopen(req, timeout=0):
        cap["url"], cap["ct"], cap["body"], cap["auth"] = req.full_url, req.get_header("Content-type"), req.data, req.get_header("Authorization")
        return R(json.dumps({"data": [{"b64_json": _b64()}]}).encode())
    env.setattr(urllib.request, "urlopen", fake_urlopen)
    t = mk(tmp_path, env, lambda *a: (_ for _ in ()).throw(AssertionError("no gemini")), gemini=False, openai=True)
    out = t.edit_image(src, "خلي السماء ليلية")
    assert out.is_file()
    assert cap["url"].endswith("/v1/images/edits") and cap["auth"] == "Bearer o"
    assert cap["ct"].startswith("multipart/form-data; boundary=")
    body = cap["body"]
    assert b'name="model"' in body and b'name="image"; filename="image.jpg"' in body
    assert "خلي السماء ليلية".encode() in body and b"\xff\xd8" in body  # prompt + jpeg bytes
    assert t._ledger_rows()[-1]["vendor"] == "openai"


def test_edit_gemini_fails_then_openai(tmp_path, env):
    src = tmp_path / "s.png"; Image.new("RGB", (60, 40), "green").save(src)

    class R:
        def read(self, n=-1): return json.dumps({"data": [{"b64_json": _b64()}]}).encode()
        def __enter__(self): return self
        def __exit__(self, *a): return False
    env.setattr(urllib.request, "urlopen", lambda req, timeout=0: R())

    def h(url, body, headers):
        raise E(429)
    t = mk(tmp_path, env, h, openai=True)
    assert t.edit_image(src, "خلي السماء ليلية").is_file()


# ---------------- editing: local fallback ----------------
@pytest.mark.parametrize("instr,check", [
    ("خلي الصورة أبيض وأسود", lambda im: im.getpixel((3, 3))[0] == im.getpixel((3, 3))[1] == im.getpixel((3, 3))[2]),
    ("make it black and white", lambda im: len(set(im.getpixel((3, 3)))) == 1),
    ("دوّر الصورة 90 درجة", lambda im: im.size == (60, 100)),
    ("rotate 90 degrees left", lambda im: im.size == (60, 100)),
    ("اقلب الصورة افقي", lambda im: im.getpixel((0, 0)) != (255, 0, 0) and im.getpixel((99, 0)) == (255, 0, 0)),
    ("اقلب الصورة عمودي", lambda im: im.getpixel((0, 59)) == (255, 0, 0)),
    ("صغّر الصورة 50%", lambda im: im.size == (50, 30)),
    ("كبّر الصورة 200%", lambda im: im.size == (200, 120)),
    ("غيّر حجم الصورة 40x30", lambda im: im.size == (40, 30)),
    ("قص الصورة مربع", lambda im: im.size == (60, 60)),
    ("زوّد سطوع الصورة", lambda im: sum(im.getpixel((50, 50))) > 3 * 100),
    ("اغمق الصورة", lambda im: sum(im.getpixel((50, 50))) < 3 * 100),
    ("عكس الألوان", lambda im: im.getpixel((50, 50)) == (127, 127, 127)),
    ("سيبيا", lambda im: im.getpixel((50, 50))[0] > im.getpixel((50, 50))[2]),
    ("غبّش الصورة", lambda im: im.size == (100, 60)),
    ("حسّن الصورة", lambda im: im.size == (100, 60)),
    ("زوّد التباين", lambda im: im.size == (100, 60)),
    ("زوّد التشبع", lambda im: im.size == (100, 60)),
    ("زوّد حدة الصورة", lambda im: im.size == (100, 60)),
])
def test_local_edit_when_no_keys(tmp_path, env, instr, check):
    src = tmp_path / "s.png"
    im = Image.new("RGB", (100, 60), (128, 128, 128))
    for x in range(0, 50):
        for y in range(0, 60):
            im.putpixel((x, y), (255, 0, 0)) if x < 10 and y < 60 else None
    im.save(src)
    t = MediaStudyTools(tmp_path, llm=None)
    for _ in range(3):
        out = t.edit_image(src, instr)
        with Image.open(out) as res:
            assert check(res.convert("RGB")), instr
    assert "محليًا" in t.last_edit_note and t._ledger_rows()[-1]["vendor"] == "local"


def test_local_edit_after_cloud_quota_failure_says_why(tmp_path, env):
    src = tmp_path / "s.png"; Image.new("RGB", (50, 50), "blue").save(src)

    def h(url, body, headers):
        raise E(429)
    t = mk(tmp_path, env, h)
    out = t.edit_image(src, "خلي الصورة أبيض وأسود")
    assert out.is_file() and "فشل" in t.last_edit_note


def test_complex_edit_without_keys_gives_actionable_error(tmp_path, env):
    src = tmp_path / "s.png"; Image.new("RGB", (50, 50), "blue").save(src)
    with pytest.raises(MediaStudyError) as ei:
        MediaStudyTools(tmp_path, llm=None).edit_image(src, "ضيف قطة جنب الراجل")
    assert "GEMINI_API_KEY" in str(ei.value) and "أبيض وأسود" in str(ei.value)


def test_exif_rotated_jpeg_edits_locally(tmp_path, env):
    src = tmp_path / "e.jpg"
    im = Image.new("RGB", (80, 40), "green")
    ex = Image.Exif(); ex[274] = 6
    im.save(src, exif=ex.tobytes())
    out = MediaStudyTools(tmp_path, llm=None).edit_image(src, "أبيض وأسود")
    with Image.open(out) as r:
        assert r.size == (40, 80)
