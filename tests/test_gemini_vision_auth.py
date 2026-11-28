import json
import urllib.request
from loky_computer_agent import GeminiVision

class Response:
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return json.dumps({"candidates": [{"content": {"parts": [{"text": "{}"}]}}]}).encode()

def test_gemini_vision_key_is_header_only(monkeypatch):
    captured = {}
    def fake_urlopen(req, timeout=0):
        captured["url"] = req.full_url
        captured["headers"] = dict(req.header_items())
        return Response()
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    GeminiVision("test-secret")("system", "describe", b"jpeg", json_mode=True)
    assert "key=" not in captured["url"]
    assert captured["headers"].get("X-goog-api-key") == "test-secret"
