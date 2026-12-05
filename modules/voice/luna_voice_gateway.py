"""Loopback-only OpenAI-compatible gateway backed by LUNA's configured ModelRouter.

LiveKit and Pipecat both connect to this gateway, so their LLM calls reuse LUNA's
provider selection/fallback policy instead of storing a second provider key.
The gateway never binds to a non-loopback interface.
"""
from __future__ import annotations

import hmac
import ipaddress
import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CORE_ROOT = PROJECT_ROOT / "modules" / "core"
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))
load_dotenv(PROJECT_ROOT / ".env", override=False)

MAX_BODY_BYTES = 96 * 1024
MAX_MESSAGES = 32
MAX_MESSAGE_CHARS = 12_000
MAX_TOTAL_CHARS = 48_000
MAX_COMPLETION_TOKENS = 1024


def _gateway_config() -> tuple[str, int, str]:
    host = str(os.getenv("LOKY_VOICE_GATEWAY_HOST", "127.0.0.1")).strip()
    try:
        if host.lower() == "localhost":
            loopback = True
        else:
            loopback = ipaddress.ip_address(host).is_loopback
    except ValueError:
        loopback = False
    if not loopback:
        raise RuntimeError("LUNA voice gateway must bind to localhost/loopback only.")
    try:
        port = int(os.getenv("LOKY_VOICE_GATEWAY_PORT", "8765"))
    except ValueError:
        raise RuntimeError("LOKY_VOICE_GATEWAY_PORT must be an integer.") from None
    if not 1024 <= port <= 65535:
        raise RuntimeError("LOKY_VOICE_GATEWAY_PORT must be between 1024 and 65535.")
    token = str(os.getenv("LOKY_VOICE_GATEWAY_TOKEN", "")).strip()
    if len(token) < 24:
        raise RuntimeError("Set LOKY_VOICE_GATEWAY_TOKEN to a random secret of at least 24 characters.")
    return host, port, token


def normalize_messages(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list) or not value or len(value) > MAX_MESSAGES:
        raise ValueError("messages must be a non-empty list of at most 32 entries.")
    allowed = {"system", "user", "assistant"}
    result: list[dict[str, str]] = []
    total = 0
    for row in value:
        if not isinstance(row, dict):
            raise ValueError("each message must be an object.")
        role = str(row.get("role", "")).strip().lower()
        content = row.get("content")
        if role not in allowed or not isinstance(content, str):
            raise ValueError("messages may contain only system/user/assistant string content.")
        content = content.strip()
        if not content or len(content) > MAX_MESSAGE_CHARS:
            raise ValueError("message content is empty or exceeds the per-message limit.")
        total += len(content)
        if total > MAX_TOTAL_CHARS:
            raise ValueError("conversation exceeds the total character limit.")
        result.append({"role": role, "content": content})
    return result


def _get_router():
    from lok_model_router import ModelRouter

    router = getattr(_get_router, "_router", None)
    if router is None:
        router = ModelRouter.from_env()
        # Mirror the desktop application's saved provider/model choice without
        # reading API keys from persisted JSON. The actual key still comes only
        # from the process environment / local .env.
        selection_path = PROJECT_ROOT / "provider_selection.json"
        try:
            if selection_path.is_file():
                selection = json.loads(selection_path.read_text(encoding="utf-8"))
                provider = str(selection.get("provider", "")).strip().lower()
                if provider in {"openai", "gemini"}:
                    router.configure(provider, str(selection.get("model") or "").strip() or None)
                else:
                    router.configure("gemini")
        except Exception:
            # A missing or malformed legacy selection must not expose details
            # or prevent the configured environment provider from starting.
            pass
        setattr(_get_router, "_router", router)
    return router


def _authorized(request: Request) -> None:
    token = str(os.getenv("LOKY_VOICE_GATEWAY_TOKEN", "")).strip()
    supplied = request.headers.get("authorization", "")
    expected = "Bearer " + token
    if len(token) < 24 or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid gateway credentials.")


app = FastAPI(title="LUNA Voice Gateway", docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/health")
async def health():
    try:
        _gateway_config()
        router = _get_router()
        ready = bool(router.is_ready())
        return JSONResponse(
            status_code=200 if ready else 503,
            content={"ok": ready, "service": "luna-voice-gateway"},
        )
    except Exception:
        return JSONResponse(status_code=503, content={"ok": False, "service": "luna-voice-gateway"})


@app.get("/v1/models")
async def models(request: Request):
    _authorized(request)
    router = _get_router()
    return {"object": "list", "data": [{"id": "luna-router", "object": "model", "owned_by": "luna"}]}


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    _authorized(request)
    length = request.headers.get("content-length")
    if length:
        try:
            if int(length) > MAX_BODY_BYTES:
                raise HTTPException(status_code=413, detail="Request is too large.")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid Content-Length.") from None
    raw = await request.body()
    if len(raw) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="Request is too large.")
    try:
        payload = json.loads(raw)
        messages = normalize_messages(payload.get("messages"))
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:240]) from None

    try:
        temperature = max(0.0, min(2.0, float(payload.get("temperature", 0.35))))
        max_tokens = max(1, min(MAX_COMPLETION_TOKENS, int(payload.get("max_tokens", 512))))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid generation settings.") from None

    try:
        text = _get_router().complete(
            messages,
            temperature=temperature,
            max_tokens=max_tokens,
            purpose="chat",
        )
    except Exception:
        # Provider details stay in LUNA's own diagnostics; do not leak them to peers.
        raise HTTPException(status_code=502, detail="LUNA model provider is unavailable.") from None

    completion_id = "chatcmpl-" + uuid.uuid4().hex
    created = int(time.time())
    model = "luna-router"
    if bool(payload.get("stream", False)):
        async def events():
            role = {"id": completion_id, "object": "chat.completion.chunk", "created": created,
                    "model": model, "choices": [{"index": 0, "delta": {"role": "assistant"},
                                                 "finish_reason": None}]}
            content = {"id": completion_id, "object": "chat.completion.chunk", "created": created,
                       "model": model, "choices": [{"index": 0, "delta": {"content": text},
                                                    "finish_reason": None}]}
            finish = {"id": completion_id, "object": "chat.completion.chunk", "created": created,
                      "model": model, "choices": [{"index": 0, "delta": {},
                                                   "finish_reason": "stop"}]}
            for item in (role, content, finish):
                yield "data: " + json.dumps(item, ensure_ascii=False) + "\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    return {
        "id": completion_id,
        "object": "chat.completion",
        "created": created,
        "model": model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                     "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def main() -> None:
    import uvicorn

    host, port, _ = _gateway_config()
    uvicorn.run(app, host=host, port=port, log_level="warning", access_log=False)


if __name__ == "__main__":
    main()
