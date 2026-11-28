"""Real HTTP round-trips (local fake Gemini/OpenAI server) through _post_json/_post_multipart, repeated."""
import base64, io, json, threading, urllib.request
from email.parser import BytesParser
from email import policy
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from PIL import Image

import loky_media_study_tools as m
from loky_media_study_tools import MediaStudyError, MediaStudyTools


def _png(color):
    # a solid 2px border in the colour (pixel (1,1)) over noise, so the file is a realistic size (>1KB)
    im = Image.effect_noise((96, 64), 80).convert("RGB")
    for x in range(96):
        for y in range(3):
            im.putpixel((x, y), Image.new("RGB", (1, 1), color).getpixel((0, 0)))
    b = io.BytesIO(); im.save(b, format="PNG"); return b.getvalue()


STATE = {"gemini_mode": "ok", "log": []}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        STATE["log"].append(self.path)
        if "generativelanguage" in self.headers.get("X-Orig-Host", ""):
            data = json.loads(body)
            if STATE["gemini_mode"] == "quota":
                return self._send(429, {"error": {"message": "Quota exceeded"}})
            if "retired-model" in self.path:
                return self._send(404, {"error": {"message": "not found"}})
            gen = data["generationConfig"]
            if "imageConfig" in gen and "imageSize" in gen["imageConfig"] and "flash-image:" in self.path and "3.1" not in self.path:
                return self._send(400, {"error": {"message": "imageSize unsupported"}})
            has_src = len(data["contents"][0]["parts"]) > 1
            color = "blue" if has_src else "red"
            return self._send(200, {"candidates": [{"content": {"parts": [
                {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(_png(color)).decode()}}]}}]})
        # OpenAI
        if self.path.endswith("/images/edits"):
            msg = BytesParser(policy=policy.default).parsebytes(
                b"Content-Type: " + self.headers["Content-Type"].encode() + b"\r\n\r\n" + body)
            names = {p.get_param("name", header="content-disposition") for p in msg.iter_parts()}
            assert {"model", "prompt", "image"} <= names
            return self._send(200, {"data": [{"b64_json": base64.b64encode(_png("green")).decode()}]})
        return self._send(200, {"data": [{"b64_json": base64.b64encode(_png("yellow")).decode()}]})


@pytest.fixture
def server(monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    real = urllib.request.urlopen

    def redirect(req, timeout=0):
        url = req.full_url
        host = url.split("/")[2]
        new = urllib.request.Request(url.replace("https://" + host, f"http://127.0.0.1:{srv.server_port}"),
                                     data=req.data, method=req.get_method(), headers=dict(req.header_items()))
        new.add_header("X-Orig-Host", host)
        return real(new, timeout=timeout)
    monkeypatch.setattr(urllib.request, "urlopen", redirect)
    for k in ("OPENAI_API_KEY", "LOKY_IMAGE_PROVIDER", "LOKY_FREE_IMAGE_FALLBACK", "LOKY_GEMINI_IMAGE_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    STATE.update(gemini_mode="ok", log=[])
    yield srv
    srv.shutdown()


def test_generate_and_edit_repeatedly_over_real_http(tmp_path, server):
    t = MediaStudyTools(tmp_path, llm=None)
    src = tmp_path / "src.png"; src.write_bytes(_png("white"))
    for i in range(25):
        g = t.generate_image(f"a lighthouse number {i}", enhance=False, aspect="16:9")
        with Image.open(g) as im: assert im.convert("RGB").getpixel((1, 1)) == (255, 0, 0)
        e = t.edit_image(src, f"خلي الخلفية زرقاء {i}")
        with Image.open(e) as im: assert im.convert("RGB").getpixel((1, 1)) == (0, 0, 255)
    assert len(t._ledger_rows()) == 50


def test_retired_model_env_override_falls_back_cleanly(tmp_path, server, monkeypatch):
    monkeypatch.setenv("LOKY_GEMINI_IMAGE_MODEL", "retired-model")
    with pytest.raises(MediaStudyError) as ei:
        MediaStudyTools(tmp_path, llm=None).generate_image("a cat", enhance=False)
    assert "404" in str(ei.value)


def test_quota_then_local_edit_over_real_http(tmp_path, server):
    STATE["gemini_mode"] = "quota"
    t = MediaStudyTools(tmp_path, llm=None)
    src = tmp_path / "s.png"; src.write_bytes(_png("red"))
    for _ in range(5):
        out = t.edit_image(src, "خلي الصورة أبيض وأسود")
        with Image.open(out) as im:
            r, g, b = im.convert("RGB").getpixel((1, 1)); assert r == g == b
        assert "فشل" in t.last_edit_note
    with pytest.raises(MediaStudyError) as ei:
        t.generate_image("a cat", enhance=False)
    assert "429" in str(ei.value)


def test_openai_generate_and_edit_over_real_http(tmp_path, server, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY"); monkeypatch.setenv("OPENAI_API_KEY", "o")
    t = MediaStudyTools(tmp_path, llm=None)
    src = tmp_path / "s.png"; src.write_bytes(_png("red"))
    for _ in range(10):
        with Image.open(t.generate_image("a cat", enhance=False)) as im: assert im.convert("RGB").getpixel((1, 1)) == (255, 255, 0)
        with Image.open(t.edit_image(src, "خلي السما ليلا")) as im: assert im.convert("RGB").getpixel((1, 1)) == (0, 128, 0)


def test_parallel_variants_over_real_http(tmp_path, server):
    t = MediaStudyTools(tmp_path, llm=None)
    for _ in range(5):
        paths, errs = t.generate_variants("a mountain", n=4)
        assert len(paths) == 4 and not errs and len({p.name for p in paths}) == 4
