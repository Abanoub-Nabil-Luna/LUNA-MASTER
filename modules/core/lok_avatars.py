"""صور المحادثة الدائرية القابلة للتغيير (صورتك + صورة LUNA). منطق صرف بدون Qt.

الصور المخصصة تتخزن في lok_data/avatars/ كنسخة دائرية 128px؛ لو مفيش صورة مخصصة
بيفضل الشكل الافتراضي اللي في assets/chat_avatars/ شغال زي ما هو.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

SIZE = 128
_ROLES = ("user", "luna")


def _canonical_role(role: str) -> str:
    return "luna" if str(role).strip().lower() == "loky" else str(role).strip().lower()


def _norm(t: str) -> str:
    t = re.sub(r"[\u064b-\u065f\u0640]", "", str(t or "")).strip()
    return t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"}))


def _circle(im):
    from PIL import Image, ImageDraw, ImageOps
    im = ImageOps.exif_transpose(im).convert("RGBA")
    im = ImageOps.fit(im, (SIZE, SIZE), method=Image.LANCZOS)
    mask = Image.new("L", (SIZE * 4, SIZE * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, SIZE * 4 - 1, SIZE * 4 - 1), fill=255)
    mask = mask.resize((SIZE, SIZE), Image.LANCZOS)
    out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


class AvatarStore:
    def __init__(self, base_dir):
        self.dir = Path(base_dir) / "lok_data" / "avatars"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.file = self.dir / "avatars.json"
        self.cfg = {"enabled": True, "user": "", "luna": ""}
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                # Migrate the old assistant-avatar key without losing the user's image.
                if not data.get("luna") and data.get("loky"):
                    data["luna"] = data["loky"]
                self.cfg.update({k: data[k] for k in self.cfg if k in data})
        except (OSError, ValueError):
            pass

    @property
    def enabled(self) -> bool:
        return bool(self.cfg.get("enabled", True))

    def _save(self):
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.file)

    def set_enabled(self, value: bool):
        self.cfg["enabled"] = bool(value)
        self._save()

    def custom_source(self, role):
        role = _canonical_role(role)
        src = self.cfg.get(role) or ""
        return src if src and Path(src).is_file() else ""

    def path(self, role: str):
        """مسار PNG دائري للصورة المخصصة، أو None (= استخدم الافتراضي / الصور متوقفة)."""
        role = _canonical_role(role)
        if role not in _ROLES:
            return None
        src = self.custom_source(role)
        if not src:
            return None
        from PIL import Image
        stamp = f"{src}|{Path(src).stat().st_mtime_ns}"
        out = self.dir / f"{role}_{hashlib.sha1(stamp.encode('utf-8', 'ignore')).hexdigest()[:10]}.png"
        if not out.is_file():
            with Image.open(src) as im:
                im.load()
                _circle(im).save(out, format="PNG")
            for old in self.dir.glob(f"{role}_*.png"):
                if old != out and not old.name.startswith(f"{role}_source"):
                    old.unlink(missing_ok=True)
        return str(out)

    def set_image(self, role: str, image_path):
        from PIL import Image
        role = _canonical_role(role)
        if role not in _ROLES:
            raise ValueError("نوع الصورة غير معروف.")
        p = Path(str(image_path)).expanduser()
        if not p.is_file() or p.stat().st_size > 20 * 1024 * 1024:
            raise ValueError("ملف الصورة غير موجود أو أكبر من 20MB.")
        try:
            with Image.open(p) as im:
                im.verify()
        except Exception:
            raise ValueError("الملف ده مش صورة صالحة (PNG/JPG/WEBP).") from None
        keep = self.dir / f"{role}_source{p.suffix.lower() or '.png'}"
        for old in self.dir.glob(f"{role}_source.*"):
            if old != p:
                old.unlink(missing_ok=True)
        if p.resolve() != keep.resolve():
            keep.write_bytes(p.read_bytes())
        self.cfg[role] = str(keep)
        self._save()
        return self.path(role) or ""

    def reset(self, role: str):
        role = _canonical_role(role)
        if role not in _ROLES:
            return
        self.cfg[role] = ""
        for old in self.dir.glob(f"{role}_source.*"):
            old.unlink(missing_ok=True)
        self._save()

    def handle_command(self, text: str, attached_image=None):
        """(reply, changed) أو None."""
        t = _norm(text)
        if re.match(r"^(?:وقف|اقفل|اخفي|عطل)\s+(?:ال)?صور\s+(?:ال)?(?:شخصيه|شات|محادثه)$", t):
            self.set_enabled(False)
            return "تمام، شلت الصور الدائرية من الشات.", True
        if re.match(r"^(?:فعل|شغل|اظهر)\s+(?:ال)?صور\s+(?:ال)?(?:شخصيه|شات|محادثه)$", t):
            self.set_enabled(True)
            return "رجّعت الصور الدائرية جنب الرسائل.", True
        if re.match(r"^(?:رجع|ارجع|ريسيت)\s+صور[هة]?\s*(?:لونا|luna|لوكي|لوك|loky)(?:\s+(?:للافتراضي|الاصليه))?$", t, re.I):
            self.reset("luna")
            return "رجّعت صورة لونا للشكل الافتراضي.", True
        if re.match(r"^(?:رجع|ارجع|ريسيت)\s+صورتي(?:\s+(?:للافتراضي|الاصليه))?$", t):
            self.reset("user")
            return "رجّعت صورتك للشكل الافتراضي.", True
        role, rest = None, ""
        m = (re.match(r"^(?:غير|غيري|عدل|ضيف|حط|خلي)\s+صور[هة]?\s*(?:لونا|luna|لوكي|لوك|loky)\s*(.*)$", t, re.I)
             or re.match(r"^خلي\s+(?:دي|ديه|الصور[هة]\s*دي|الصور[هة]\s*ديه)\s+صور[هة]?\s*(?:لونا|luna|لوكي|لوك|loky)\s*(.*)$", t, re.I))
        if m:
            role, rest = "luna", m.group(1)
        else:
            m = (re.match(r"^(?:غير|غيري|عدل|ضيف|حط)\s+صورتي\s*(.*)$", t)
                 or re.match(r"^خلي\s+(?:دي|ديه|الصور[هة]\s*دي|الصور[هة]\s*ديه|الصور[هة])\s+صورتي\s*(.*)$", t))
            if m:
                role, rest = "user", m.group(1)
        if not role:
            return None
        src = attached_image or (str(text).split(None, 2)[-1].strip().strip('"\'«»') if rest.strip() else None)
        if not src:
            return ("ابعتلي الصورة كمرفق مع الأمر، أو اكتب المسار: «غيّر صورتي C:\\Users\\...\\me.jpg».", False)
        try:
            self.set_image(role, src)
        except ValueError as error:
            return str(error), False
        return ("حطيت صورتك جنب رسائلك ✅" if role == "user" else "غيّرت صورة لونا ✅"), True
