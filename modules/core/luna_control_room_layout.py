"""Persistent panel layout (visibility + order) for the holographic control room.

Pure state manager: the Qt room applies it, this module never imports Qt, so
layout logic is testable offscreen. The layout file is written atomically and
validated defensively — a corrupted or foreign file falls back to defaults
instead of breaking the room.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

LAYOUT_VERSION = 1


class ControlRoomLayoutManager:
    """Visibility + ordering for a fixed set of panel keys."""

    def __init__(
        self,
        panel_keys,
        *,
        persist_path: str | Path | None = None,
    ) -> None:
        keys = list(dict.fromkeys(str(k) for k in panel_keys))
        if not keys:
            raise ValueError("At least one panel key is required.")
        self._keys = keys
        self._key_set = set(keys)
        self._order: list[str] = list(keys)
        self._hidden: set[str] = set()
        self.persist_path = Path(persist_path) if persist_path else None

    # ── state ────────────────────────────────────────────────────────────
    @property
    def order(self) -> list[str]:
        return list(self._order)

    def visible_keys(self) -> list[str]:
        return [key for key in self._order if key not in self._hidden]

    def is_hidden(self, key: str) -> bool:
        self._require_key(key)
        return key in self._hidden

    # ── mutations ────────────────────────────────────────────────────────
    def _require_key(self, key: str) -> None:
        if key not in self._key_set:
            raise KeyError(f"Unknown panel key: {key!r}.")

    def hide(self, key: str) -> bool:
        """Hide one panel. Returns False when it was already hidden."""
        self._require_key(key)
        if key in self._hidden:
            return False
        self._hidden.add(key)
        return True

    def restore(self, key: str) -> bool:
        """Show one panel again. Returns False when it was already visible."""
        self._require_key(key)
        if key not in self._hidden:
            return False
        self._hidden.discard(key)
        return True

    def restore_all(self) -> int:
        restored = len(self._hidden)
        self._hidden.clear()
        return restored

    def move(self, key: str, steps: int) -> bool:
        """Shift a panel within the visible order by ``steps`` (+ right/down)."""
        self._require_key(key)
        steps = int(steps)
        if steps == 0:
            return False
        current = self.visible_keys()
        if key not in current:
            return False
        index = current.index(key)
        new_index = max(0, min(len(current) - 1, index + steps))
        if new_index == index:
            return False
        current.insert(new_index, current.pop(index))
        # Rebuild the full order preserving hidden panels at their relative end.
        hidden = [k for k in self._order if k in self._hidden]
        self._order = current + hidden
        return True

    # ── persistence ──────────────────────────────────────────────────────
    def to_dict(self) -> dict[str, object]:
        return {
            "version": LAYOUT_VERSION,
            "order": list(self._order),
            "hidden": sorted(self._hidden),
        }

    def apply_dict(self, data: object) -> None:
        """Load layout from untrusted data; anything invalid is ignored."""
        if not isinstance(data, dict) or data.get("version") != LAYOUT_VERSION:
            return
        raw_order = data.get("order")
        raw_hidden = data.get("hidden")
        if isinstance(raw_order, list):
            seen: list[str] = []
            for key in raw_order:
                key = str(key)
                if key in self._key_set and key not in seen:
                    seen.append(key)
            for key in self._keys:  # panels unknown to the file keep their place
                if key not in seen:
                    seen.append(key)
            self._order = seen
        if isinstance(raw_hidden, list):
            hidden = {str(k) for k in raw_hidden}
            # Never allow hiding every panel from a stale file.
            visible = [k for k in self._order if k not in hidden]
            if visible:
                self._hidden = {k for k in hidden if k in self._key_set}

    def save(self) -> bool:
        """Atomically persist the layout; returns False when no path is set."""
        if self.persist_path is None:
            return False
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.persist_path.with_suffix(self.persist_path.suffix + ".tmp")
        tmp_path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(tmp_path, self.persist_path)
        return True

    def load(self) -> bool:
        """Load a persisted layout; corrupted files fall back to defaults."""
        if self.persist_path is None or not self.persist_path.exists():
            return False
        try:
            data = json.loads(self.persist_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        self.apply_dict(data)
        return True


__all__ = ["ControlRoomLayoutManager", "LAYOUT_VERSION"]
