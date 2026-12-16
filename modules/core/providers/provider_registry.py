"""Single source of truth for VEIO's model-provider adapters.

Capabilities describe what the current VEIO ModelRouter actually implements,
not every feature that a provider's hosted models may offer.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from types import MappingProxyType
from typing import Any


@dataclass(frozen=True)
class RuntimeCapabilities:
    text_chat: bool = True
    image_input: bool = False
    video_input: bool = False
    audio_input: bool = False
    audio_output: bool = False
    streaming: bool = False
    native_tool_calls: bool = False
    structured_output: bool = False


@dataclass(frozen=True)
class ProviderDefinition:
    provider_id: str
    label: str
    protocol: str
    default_model: str
    default_endpoint: str
    api_key_env: str | None
    model_env: str
    endpoint_env: str
    local: bool = False
    capabilities: RuntimeCapabilities = RuntimeCapabilities()
    note: str = ""


_TEXT_ONLY = RuntimeCapabilities()
_OPENAI_COMPAT_STREAMING = RuntimeCapabilities(streaming=True)
_GEMINI_RUNTIME = RuntimeCapabilities(image_input=True, streaming=True)


_PROVIDER_DEFINITIONS = {
    "gemini": ProviderDefinition(
        "gemini", "✨ Gemini", "google-generate-content",
        "gemini-3.8-flash", "https://generativelanguage.googleapis.com/v1beta",
        "GEMINI_API_KEY", "LOKY_GEMINI_MODEL", "LOKY_GEMINI_BASE_URL",
        capabilities=_GEMINI_RUNTIME,
    ),
    "groq": ProviderDefinition(
        "groq", "⚡ Groq", "openai-compatible-chat",
        "openai/gpt-oss-20b", "https://api.groq.com/openai/v1",
        "GROQ_API_KEY", "LOKY_GROQ_MODEL", "LOKY_GROQ_BASE_URL",
        capabilities=_OPENAI_COMPAT_STREAMING,
        note="Keeps the existing Groq default and legacy LOKY_CHAT_MODEL override.",
    ),
    "openai": ProviderDefinition(
        "openai", "🤖 OpenAI", "openai-compatible-chat",
        "gpt-6.3-astra", "https://api.openai.com/v1",
        "OPENAI_API_KEY", "LOKY_OPENAI_MODEL", "LOKY_OPENAI_BASE_URL",
        capabilities=_OPENAI_COMPAT_STREAMING,
    ),
    "anthropic": ProviderDefinition(
        "anthropic", "🟣 Anthropic", "anthropic-messages",
        "claude-opus-5-5", "https://api.anthropic.com/v1",
        "ANTHROPIC_API_KEY", "LOKY_ANTHROPIC_MODEL", "LOKY_ANTHROPIC_BASE_URL",
    ),
    "ollama": ProviderDefinition(
        "ollama", "🖥️ Ollama (محلي)", "ollama-chat",
        "llama3.2", "http://127.0.0.1:11434",
        None, "LOKY_OLLAMA_MODEL", "LOKY_OLLAMA_BASE_URL", local=True,
        note="Only a localhost/loopback endpoint is accepted as local.",
    ),
    "nvidia": ProviderDefinition(
        "nvidia", "🟢 NVIDIA NIM", "openai-compatible-chat",
        "nvidia/nemotron-3-ultra-550b-a55b", "https://integrate.api.nvidia.com/v1",
        "NVIDIA_API_KEY", "LOKY_NVIDIA_MODEL", "LOKY_NVIDIA_BASE_URL",
        capabilities=_OPENAI_COMPAT_STREAMING,
        note="Includes the existing Nemotron-specific request controls.",
    ),
    "deepseek": ProviderDefinition(
        "deepseek", "🔷 DeepSeek", "openai-compatible-chat",
        "deepseek-flash", "https://api.deepseek.com",
        "DEEPSEEK_API_KEY", "LOKY_DEEPSEEK_MODEL", "LOKY_DEEPSEEK_BASE_URL",
        capabilities=RuntimeCapabilities(
            image_input=True, native_tool_calls=True, streaming=True, structured_output=True
        ),
        note="DeepSeek Flash image input, JSON-object mode, and native function tools use VEIO's validated runtime; native tools remain in the non-streaming ToolAgent path.",
    ),
    "mistral": ProviderDefinition(
        "mistral", "🟠 Mistral", "openai-compatible-chat",
        "mistral-small-latest", "https://api.mistral.ai/openai/v1",
        "MISTRAL_API_KEY", "LOKY_MISTRAL_MODEL", "LOKY_MISTRAL_BASE_URL",
        capabilities=_OPENAI_COMPAT_STREAMING,
        note="Uses Mistral's documented OpenAI-compatible endpoint (currently public preview).",
    ),
    "qwen": ProviderDefinition(
        "qwen", "🌟 Qwen (Alibaba)", "openai-compatible-chat",
        "qwen4-max", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        "DASHSCOPE_API_KEY", "LOKY_QWEN_MODEL", "LOKY_QWEN_BASE_URL",
        capabilities=_OPENAI_COMPAT_STREAMING,
        note="Supports a region/workspace-specific base URL through LOKY_QWEN_BASE_URL.",
    ),
}

PROVIDER_REGISTRY = MappingProxyType(_PROVIDER_DEFINITIONS)

_PROVIDER_ALIASES = {
    "claude": "anthropic",
    "google": "gemini",
    "nvidia-nim": "nvidia",
    "nemotron": "nvidia",
    "deep-seek": "deepseek",
    "mistralai": "mistral",
    "dashscope": "qwen",
    "alibaba": "qwen",
    "alibaba-cloud": "qwen",
}
for _provider_id in PROVIDER_REGISTRY:
    _PROVIDER_ALIASES[_provider_id] = _provider_id
PROVIDER_ALIASES = MappingProxyType(_PROVIDER_ALIASES)

PROVIDER_LABELS = MappingProxyType({
    provider_id: definition.label
    for provider_id, definition in PROVIDER_REGISTRY.items()
})


def normalize_provider(provider: str) -> str:
    name = str(provider or "").strip().lower()
    try:
        return PROVIDER_ALIASES[name]
    except KeyError:
        available = "، ".join(PROVIDER_LABELS.values())
        raise ValueError(f"المزود غير مدعوم: {provider}. المتاح: {available}.") from None


def provider_catalog() -> list[dict[str, Any]]:
    """Return safe adapter metadata; never includes credentials or runtime state."""
    return [
        {
            **asdict(definition),
            "capabilities": asdict(definition.capabilities),
        }
        for definition in PROVIDER_REGISTRY.values()
    ]
