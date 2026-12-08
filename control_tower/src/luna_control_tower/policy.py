from __future__ import annotations

import re
from dataclasses import dataclass

CLASSIFICATIONS = {"PUBLIC", "INTERNAL", "CONFIDENTIAL", "SECRET"}
ALLOWED_QUOTA_STATES = {"AVAILABLE", "LOW", "NOT_APPLICABLE"}
CONFIRMED_ELIGIBILITY_STATES = {
    "CONFIRMED",
    "PARENTAL_CONSENT_CONFIRMED",
    "AGE_AND_FEATURE_ELIGIBILITY_CONFIRMED",
    "FREE_PLAN_VERIFIED",
}

# Heuristic blockers, not a complete DLP/security scanner.
_SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)\b(api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*['\"]?[^\s'\"]{8,}"),
    re.compile(r"(?i)\b(password|passwd)\s*[:=]\s*['\"]?[^\s'\"]{6,}"),
]


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str


def detect_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in _SECRET_PATTERNS)


def validate_handoff(
    *,
    provider: dict,
    classification: str,
    prompt: str,
    external_approval: bool = False,
) -> PolicyDecision:
    level = classification.upper().strip()
    if level not in CLASSIFICATIONS:
        return PolicyDecision(False, "Unknown data classification.")
    if level in {"CONFIDENTIAL", "SECRET"}:
        return PolicyDecision(False, f"{level} data must not be sent to external providers.")
    if detect_secret(prompt):
        return PolicyDecision(False, "Potential credential or secret detected in prompt.")
    if level == "INTERNAL" and not external_approval:
        return PolicyDecision(False, "INTERNAL data requires explicit external-sharing approval.")
    if not bool(provider.get("enabled", 0)):
        return PolicyDecision(False, "Provider is disabled.")
    if provider.get("eligibility_state") not in CONFIRMED_ELIGIBILITY_STATES:
        return PolicyDecision(False, "Provider age/terms eligibility has not been confirmed.")
    if provider.get("quota_state") not in ALLOWED_QUOTA_STATES:
        return PolicyDecision(False, "Provider free quota is unknown, exhausted, or on cooldown.")
    return PolicyDecision(True, "Policy checks passed; the user must send the handoff manually.")
