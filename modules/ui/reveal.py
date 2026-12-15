"""Safe progressive presentation of a complete LUNA reply in a native chat bubble.

The full reply is persisted by main.py immediately. This controller only paces
the on-screen rendering; it never streams, edits, or truncates model output.
"""
from __future__ import annotations
import os

from luna_design.message_meta import reveal_steps


def reveal_enabled() -> bool:
    reduced = os.environ.get("VEIO_REDUCE_MOTION", os.environ.get("LUNA_REDUCE_MOTION", "0"))
    return reduced != "1" and os.environ.get("VEIO_REVEAL", "1") != "0"


class ReplyReveal:
    """Own at most one progressive message in a ChatTranscript."""

    def __init__(self, transcript, render, on_tick=None, parent=None):
        from PySide6.QtCore import QTimer
        self._transcript = transcript
        self._render = render
        self._on_tick = on_tick
        self._timer = QTimer(parent or transcript)
        self._timer.setInterval(24)
        self._timer.timeout.connect(self._tick)
        self._text = ""
        self._steps = []
        self._index = 0
        self._bubble = None

    def cancel(self) -> None:
        """Stop and invalidate a reveal before clearing or switching sessions."""
        self._timer.stop()
        self._steps = []
        self._index = 0
        self._bubble = None
        self._text = ""

    def running(self) -> bool:
        return self._timer.isActive()

    def finish(self) -> None:
        """Show the complete persisted reply before another message is appended."""
        bubble = self._bubble
        if bubble is None:
            self._timer.stop()
            self._steps = []
            return
        self._timer.stop()
        self._steps = []
        self._index = 0
        try:
            bubble.browser.setHtml(self._render(self._text, True))
        except Exception:
            pass
        self._bubble = None
        self._text = ""
        if self._on_tick:
            self._on_tick(True)

    def start(self, text: str, *, sender="LOKY", index=None,
              can_regen=False, timestamp="") -> bool:
        """Append a first frame and reveal the remainder on a 24 ms timer."""
        value = str(text or "")
        if not reveal_enabled():
            return False
        steps = reveal_steps(value)
        if len(steps) < 2:
            return False
        self.cancel()
        try:
            bubble = self._transcript.append_message(
                self._render(value[:steps[0]], False),
                sender=sender, index=index, can_regen=can_regen,
                timestamp=timestamp,
            )
            self._bubble = bubble
            self._text = value
            self._steps = steps
            self._index = 1
            self._timer.start()
            return True
        except Exception:
            self._timer.stop()
            self._steps = []
            if self._bubble is not None:
                try:
                    self._bubble.browser.setHtml(self._render(value, True))
                    self._bubble = None
                    self._text = ""
                    return True
                except Exception:
                    self._bubble = None
            return False

    def _tick(self) -> None:
        if self._bubble is None or not self._steps:
            self._timer.stop()
            return
        try:
            if self._index >= len(self._steps):
                self.finish()
                return
            end = self._steps[self._index]
            final = end >= len(self._text)
            self._bubble.browser.setHtml(self._render(self._text[:end], final))
            self._index += 1
            if final or self._index >= len(self._steps):
                self._timer.stop()
                self._steps = []
                self._bubble = None
                self._text = ""
            if self._on_tick:
                self._on_tick(final)
        except Exception:
            self.finish()
