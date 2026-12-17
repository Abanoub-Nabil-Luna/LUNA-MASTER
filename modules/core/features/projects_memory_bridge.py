# -*- coding: utf-8 -*-
"""جسر Projects × الذاكرة الموحدة (بنود إغلاق 27–51) — منطق خالص بلا واجهة.

الفجوة التي تسدّها هذه الوحدة:
    مخزن المشاريع (ProjectWorkspaceStore) يخزّن `memory_namespace` لكل مشروع
    كميتاداتا للعرض فقط، ولا يوجد أي مسار يستخدمه فعليًا: محادثة المشروع
    الجديدة لا تسترجع شيئًا من محادثاته السابقة، والمرفقات بلا مسار استرجاع،
    والروابط بلا معلومات مرتبطة، وحذف المشروع لا ينسف ذاكرته.

الحل — بلا أي محرك ذاكرة ثانٍ ولا قاعدة بيانات مكررة:
    كل شيء يمر عبر محرك الذاكرة الموحد الموجود (SemanticMemory في
    modules/core/memory/loky_memory_plus.py) بقيمته `project` كمساحة عزل:
    `project:<project-id>` — نفس القيمة المخزنة في project.json.
    بيانات المصدر (provenance) تُحفظ داخل حقل `meta` الخاص بالعنصر
    (أُضيف للمحرك بإضافة خالصة لا تغيّر أي مسار قائم): أصل المعلومة
    (محادثة/رد/مرفق/رابط/تعليمات المشروع)، ومعرّف المحادثة أو اسم المرفق أو
    الرابط، وتاريخ التسجيل — فتظهر مع كل نتيجة استرجاع مصدّرة بتاريخها.

الضمانات:
- عزل تام بين مشاريع: كل عمليات الكتابة والاسترجاع تمر بفلتر
  `project=namespace` الخاص بالمشروع؛ ذاكرة مشروع لا تظهر أبدًا لمشروع آخر.
- الذاكرة العامة للمستخدم (مساحة `personal`) تبقى كما هي تمامًا وتُسترجع
  بين المحادثات كما كان؛ هذا الجسر يضيف فوقها فقط، ولا يعدّل مساراتها.
- الاستمرارية على القرص: كل شيء في ملف الذاكرة الموحد الموجود
  (`lok_data/semantic_memory.json`) وفهرس المحادثات في `project.json`
  — كلاهما يُعاد تحميله عند تشغيل التطبيق، فسياق المشروع يبقى بعد
  الإغلاق وإعادة التشغيل.
- الحذف والنسيان والتعديل والمزامنة: `sync_project` يطابق حالة
  project.json (تعليمات/روابط/مرفقات/محادثات مرتبطة) مع مساحة الذاكرة
  ويحذف كل ما استقدم من عناصر لم تعد موجودة، و`purge_project` ينظف
  مساحة المشروع كاملة عند حذفه نهائيًا.
- لا تنفيذ لأي تعليمات أو روابط أو ملفات: الفهرسة قراءة نصية محدودة
  (نفس حدود قارئ مرفقات المشاريع القائم: 200KB ونفس امتدادات النصوص)،
  والاسترجاع إرجاع نص مرجعي موسوم بـ«معلومة ممكن تفيد» لا تعليمات.
"""
from __future__ import annotations

import os
import re
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

# نفس امتدادات النصوص المقبولة في قارئ مرفقات المشاريع القائم
# (modules/services/workspace_agent_tools.py) حتى لا يوجد مسارَان متعارضان.
_TEXT_SUFFIXES = {
    ".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".jsonl",
    ".py", ".js", ".ts", ".tsx", ".jsx", ".css", ".html", ".htm",
    ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".log", ".sql",
}

# أسماء محمية لا تُفهرس محتواها أبدًا (نفس روح قائمة الحماية في الأدوات).
_PROTECTED_ATTACHMENT_NAMES = {
    ".env", "credentials.json", "secrets.json", "user_profile.json",
    "provider_selection.json", "attachment_memory.json", "memory.json",
    "chat_history.json", "id_rsa", "id_ed25519",
}

NAMESPACE_PREFIX = "project:"

# أصول المعلومات الموثقة — كل عنصر ذاكرة يأتي من أصل واحد معلن.
ORIGIN_CHAT = "chat"                    # رسالة مستخدم في محادثة مرتبطة بالمشروع
ORIGIN_REPLY = "assistant"              # رد سابق داخل نفس المحادثات
ORIGIN_META = "project_meta"            # تعليمات/وصف المشروع نفسه
ORIGIN_ATTACHMENT = "attachment"        # محتوى مرفق مشروع
ORIGIN_LINK = "link"                    # مرجع/رابط مشروع

# حدود صادقة وموثقة (لا أرقام مخترعة):
MAX_EXCHANGE_CHARS = 600          # حد المحرك نفسه لطول نص العنصر
MAX_META_TEXT_CHARS = 600         # نفس الحد لتعليمات/وصف المشروع المفهرسة
MAX_ATTACHMENT_READ_BYTES = 200_000   # نفس حد read_project_attachment القائم
MAX_CHUNK_CHARS = 560             # ≤ حد المحرك (600) بعد إضافة الترويسة
MAX_CHUNKS_PER_ATTACHMENT = 60    # سقف صريح: 60×600 ≈ 36 ألف حرف لكل مرفق
MAX_NAMESPACE_LIST = 1200         # سقف قراءة عناصر مساحة المشروع في المزامنة
MAX_RECALL_BLOCK_CHARS = 4_000    # سقف كتلة الاسترجاع المُدرجة في الرسالة
GLOBAL_RECALL_KINDS = ("user", "semantic", "episodic", "procedural")

_PROJECT_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}$")


class ProjectMemoryBridgeError(ValueError):
    """طلب غير صالح لجسر ذاكرة المشاريع."""


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


def namespace_for(project_id: str) -> str:
    """المساحة الموحدة لمشروع: `project:<id>` — مطابقة لقيمة project.json."""
    project_id = str(project_id or "").strip()
    if not _PROJECT_ID_RE.fullmatch(project_id) or ".." in project_id:
        raise ProjectMemoryBridgeError("invalid project id")
    return f"{NAMESPACE_PREFIX}{project_id}"


def project_id_from_namespace(namespace: str) -> str:
    """استخراج معرف المشروع من مساحة ذاكرة، أو '' إن لم تكن مساحة مشروع."""
    value = str(namespace or "").strip()
    if value.startswith(NAMESPACE_PREFIX):
        candidate = value[len(NAMESPACE_PREFIX):]
        if _PROJECT_ID_RE.fullmatch(candidate) and ".." not in candidate:
            return candidate
    return ""


def _clip(text: str, limit: int) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


def _safe_attachment_name(value: Any) -> str:
    filename = str(value or "").strip()
    invalid = set('<>:"|?*\\/')
    if (
        not filename
        or filename in {".", ".."}
        or len(filename) > 180
        or any(ord(ch) < 32 or ch in invalid for ch in filename)
        or filename.casefold() in _PROTECTED_ATTACHMENT_NAMES
    ):
        raise ProjectMemoryBridgeError("invalid attachment filename")
    return filename


class ProjectMemoryBridge:
    """الربط الوحيد بين ProjectWorkspaceStore وذاكرة SemanticMemory الموحدة.

    لا ينشئ أي تخزين جديد: يقرأ project.json عبر المخزن القائم، ويكتب/يبحث
    في محرك الذاكرة الموحد القائم بمساحة `project:<id>`، ويحفظ provenance
    كل معلومة في حقل `meta` للعنصر.
    """

    def __init__(self, project_store: Any, memory: Any):
        if project_store is None or not callable(getattr(project_store, "get_project", None)):
            raise ProjectMemoryBridgeError("ProjectWorkspaceStore is required")
        if memory is None or not callable(getattr(memory, "add", None)):
            raise ProjectMemoryBridgeError("SemanticMemory instance is required")
        self.store = project_store
        self.memory = memory
        # خريطة مزامنة رخيصة: project_id -> بصرة الحالة الأخيرة التي تمت مطابقتها
        # (updated_at وحده بدقة الثانية لا يكفي: تعديل داخل نفس الثانية لازم يُكتشف).
        self._last_sync: dict[str, tuple] = {}
        self._sync_lock = threading.Lock()

    # ------------------------------------------------------------------ كتابة
    def remember_exchange(
        self,
        project_id: str,
        conversation_id: str,
        text: str,
        *,
        role: str = "user",
        source: str = "chat",
    ) -> dict[str, Any] | None:
        """تسجيل ما قيل في محادثة مرتبطة بالمشروع داخل مساحة المشروع.

        كل تبادل يُحفظ كذاكرة `episodic` في namespace المشروع مع provenance
        كامل: معرّف المحادثة والدور (مستخدم/مساعد) وتاريخ التسجيل — فتستطيع
        محادثة جديدة لاحقة (حتى بعد إعادة تشغيل التطبيق) أن تسترجعه بالبحث.
        """
        pid = str(project_id or "").strip()
        if not pid:
            raise ProjectMemoryBridgeError("project id is required")
        body = _clip(text, MAX_EXCHANGE_CHARS)
        if len(body) < 2:
            return None
        namespace = namespace_for(pid)
        conversation_id = _clip(conversation_id, 120)
        role = "assistant" if str(role).strip().casefold() == "assistant" else "user"
        provenance = {
            "origin": ORIGIN_REPLY if role == "assistant" else ORIGIN_CHAT,
            "conversation_id": conversation_id,
            "role": role,
            "recorded_at": _now_iso(),
        }
        result = self.memory.add(
            body, kind="episodic", project=namespace, source=source,
            meta={"provenance": provenance},
        )
        return result if isinstance(result, dict) else None

    def index_project_meta(self, project_id: str) -> dict[str, int]:
        """فهرسة اسم/وصف/تعليمات المشروع نفسها كذاكرة `project` قابلة للبحث.

        مطابقة صريحة (idempotent): العنصر الموجود بنفس النص يبقى كما هو،
        والنص المتغيّر (تعديل التعليمات/الوصف) يستبدل القديم — يُحذف العنصر
        القديم من نفس المساحة ويُضاف الجديد — فلا تبقى نسخة قديمة مضللة.
        """
        project = self.store.get_project(str(project_id or "").strip())
        namespace = namespace_for(project["id"])
        name = str(project.get("name", "") or "").strip()
        desired: dict[str, str] = {}
        description = str(project.get("description", "") or "").strip()
        instructions = str(project.get("instructions", "") or "").strip()
        if description:
            desired["description"] = f"وصف المشروع «{name}»: {description}"[:MAX_META_TEXT_CHARS]
        if instructions:
            desired["instructions"] = f"تعليمات المشروع «{name}»: {instructions}"[:MAX_META_TEXT_CHARS]
        existing = self._find_items(
            namespace,
            lambda item: (item.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_META,
        )
        counts = {"indexed": 0, "skipped": 0, "unchanged": 0}
        for item in existing:
            field = str((item.get("meta") or {}).get("provenance", {}).get("field", ""))
            if field in desired and str(item.get("text", "")) == desired[field]:
                desired.pop(field)  # محفوظ كما هو — لا إعادة إضافة ولا تغيير معرف
                counts["unchanged"] += 1
                continue
            # عنصر meta قديم أو معدّل أو لحقل لم يعد موجودًا → يُنسى من المساحة.
            self.memory.delete_item(item.get("id", ""))
        for field, text in desired.items():
            self.memory.add(
                text, kind="project", project=namespace, source="project_meta",
                meta={"provenance": {
                    "origin": ORIGIN_META,
                    "field": field,
                    "project_name": name[:120],
                    "recorded_at": _now_iso(),
                }},
            )
            counts["indexed"] += 1
        counts["skipped"] = max(0, 2 - (len(desired) + counts["indexed"] + counts["unchanged"]))
        return counts

    def index_link(self, project_id: str, url: str, label: str = "") -> dict[str, Any] | None:
        """ربط رابط المشروع بمعلومة قابلة للاسترجاع (بياناته ومرجعه).

        لا يفتح الرابط ولا يجلب شيئًا من الشبكة — يوثّق وجوده وعنوانه داخل
        مساحة المشروع بـprovenance يحمل الرابط نفسه وتاريخ إضافته، فتظهر
        مراجع المشروع في نتائج الاسترجاع ذات الصلة.
        """
        project = self.store.get_project(str(project_id or "").strip())
        namespace = namespace_for(project["id"])
        safe_url = str(url or "").strip()
        try:
            parsed = urlsplit(safe_url)
        except ValueError as exc:
            raise ProjectMemoryBridgeError("invalid link") from exc
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            raise ProjectMemoryBridgeError("only absolute HTTP(S) links are allowed")
        record = next(
            (row for row in (project.get("links") or []) if str(row.get("url", "")) == safe_url),
            None,
        )
        if record is None:
            return None  # الرابط ليس ضمن روابط المشروع المخزنة — لا اختراع.
        label = _clip(label or record.get("label", ""), 160)
        text = f"مرجع مشروع «{str(project.get('name', '') or '')[:80]}»: {safe_url}"
        if label:
            text += f" ({label})"
        text = text[:MAX_META_TEXT_CHARS]
        existing = self._find_items(
            namespace,
            lambda item: (
                (item.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_LINK
                and (item.get("meta") or {}).get("provenance", {}).get("url") == safe_url
            ),
        )
        existing = self._find_items(
            namespace,
            lambda item: (
                (item.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_LINK
                and (item.get("meta") or {}).get("provenance", {}).get("url") == safe_url
            ),
        )
        # العنصر بنفس النص موجود بالفعل → لا إعادة إضافة ولا تغيير معرف.
        for item in existing:
            if str(item.get("text", "")) == text:
                return {"action": "cached", "item": item}
        added_at = str(record.get("added_at", "") or "")
        for item in existing:
            self.memory.delete_item(item.get("id", ""))
        result = self.memory.add(
            text, kind="project", project=namespace, source="project_link",
            meta={"provenance": {
                "origin": ORIGIN_LINK,
                "url": safe_url,
                "label": label,
                "link_added_at": added_at,
                "recorded_at": _now_iso(),
            }},
        )
        return result

    def index_attachment_content(
        self,
        project_id: str,
        filename: str,
        *,
        force: bool = False,
    ) -> dict[str, Any]:
        """فتح مسار استرجاع مرفقات المشروع: فهرسة المحتوى النصي في مساحته.

        قراءة نصية محدودة (نفس حدود القارئ القائم: 200KB، نفس الامتدادات
        النصية) تُقسّم إلى مقاطع ≤600 حرف تُخزن كذاكرة `project` بـprovenance
        يوثّق اسم الملف ومساره النسبي وتاريخ إضافته ورقم المقطع — فيمكن البحث
        داخل ملفات المشروع من المحادثات اللاحقة. لا يُرسل أي ملف لمزود خارجي.
        """
        pid = str(project_id or "").strip()
        project = self.store.get_project(pid)
        namespace = namespace_for(project["id"])
        safe_name = _safe_attachment_name(filename)
        record = next(
            (row for row in (project.get("attachments") or [])
             if str(row.get("filename", "")) == safe_name),
            None,
        )
        if record is None:
            raise ProjectMemoryBridgeError("attachment not found in project metadata")
        added_at = str(record.get("added_at", "") or "")
        attachment_size = record.get("size_bytes")
        relative_path = str(record.get("relative_path", "") or f"attachments/{safe_name}")

        removed = self.forget_attachment(pid, safe_name) if force else 0
        fresh = [
            item for item in self._find_items(
                namespace,
                lambda item: (
                    (item.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_ATTACHMENT
                    and (item.get("meta") or {}).get("provenance", {}).get("attachment") == safe_name
                ),
            )
        ]
        if fresh and not force:
            # محتوى نفس الملف (نفس تاريخ الإضافة ونفس الحجم) مفهرس بالفعل.
            # الحجم جزء من بصمة النسخة: استبدال في نفس الثانية يُكتشف به.
            same_version = any(
                (item.get("meta") or {}).get("provenance", {}).get("attachment_added_at") == added_at
                and (item.get("meta") or {}).get("provenance", {}).get("attachment_size") == attachment_size
                for item in fresh
            )
            if same_version:
                return {"indexed": 0, "chunks": len(fresh), "cached": True, "removed_stale": removed}
            removed += self.forget_attachment(pid, safe_name)

        text = self._read_attachment_text(pid, safe_name)
        if text is None:
            return {"indexed": 0, "chunks": 0, "removed_stale": removed,
                    "reason": "not a bounded UTF-8 text attachment"}
        chunks = self._chunk_text(text)
        if not chunks:
            return {"indexed": 0, "chunks": 0, "removed_stale": removed, "reason": "empty text"}
        indexed = 0
        total = len(chunks)
        for position, chunk in enumerate(chunks, start=1):
            header = f"[مرفق المشروع {safe_name} — جزء {position}/{total}]"
            payload = f"{header} {chunk}"[:MAX_EXCHANGE_CHARS]
            result = self.memory.add(
                payload, kind="project", project=namespace, source="project_attachment",
                meta={"provenance": {
                    "origin": ORIGIN_ATTACHMENT,
                    "attachment": safe_name,
                    "relative_path": relative_path,
                    "attachment_added_at": added_at,
                    "attachment_size": attachment_size,
                    "chunk": position,
                    "chunks": total,
                    "recorded_at": _now_iso(),
                }},
            )
            if isinstance(result, dict) and result.get("action") in {"added", "merged", "replaced", "duplicate"}:
                indexed += 1
        return {"indexed": indexed, "chunks": total, "removed_stale": removed}

    # ------------------------------------------------------------------ قراءة
    def project_hits(
        self,
        project_id: str,
        query: str,
        *,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """نتائج بحث داخل مساحة المشروع فقط — بلا أي تسريب لمشاريع أخرى."""
        namespace = namespace_for(str(project_id or "").strip())
        try:
            capped = max(1, min(20, int(limit)))
        except (TypeError, ValueError):
            capped = 5
        return list(self.memory.search(query, limit=capped, project=namespace))

    def global_hits(self, query: str, *, limit: int = 2) -> list[dict[str, Any]]:
        """نتائج من الذاكرة العامة للمستخدم (مساحة `personal`) فقط.

        هذه هي ذاكرة المستخدم المحفوظة بين المحادثات كما هي — لا يلمسها هذا
        الجسر عند الكتابة، ويُسترجع منها فقط ما له صلة بالسؤال الحالي.
        """
        try:
            capped = max(0, min(10, int(limit)))
        except (TypeError, ValueError):
            capped = 2
        if capped == 0:
            return []
        hits: list[dict[str, Any]] = []
        for kind in GLOBAL_RECALL_KINDS:
            try:
                hits.extend(self.memory.search(query, limit=capped, kind=kind, project="personal"))
            except Exception:
                continue
        # إزالة التكرار بنفس المعرف (نفس العنصر قد يظهر لأكثر من نوع بحث).
        unique: dict[str, dict[str, Any]] = {}
        for item in hits:
            unique.setdefault(str(item.get("id", "")), item)
        return list(unique.values())[:capped]

    def recall_block(
        self,
        project_id: str,
        query: str,
        *,
        project_limit: int = 5,
        global_limit: int = 2,
        sync: bool = True,
    ) -> str:
        """كتلة سياق المشروع للمحادثة الجديدة — بعزل تام وبـprovenance ظاهر.

        تجمع: (1) ما قيل/تعلّمه المحرك من محادثات المشروع السابقة ومرفقاته
        ومراجعه وتعليماته (مساحة المشروع)، (2) ما له صلة من ذاكرة المستخدم
        العامة. كل سطر موسوم بأصله وتاريخه. تُرجع '' إذا لا شيء — ولا تعطل
        مسار الرسالة أبدًا.
        """
        pid = str(project_id or "").strip()
        if not pid:
            return ""
        if sync:
            try:
                self.sync_project(pid)
            except Exception:
                # فشل المزامنة لا يمنع الاسترجاع من الحالة الحالية.
                pass
        lines: list[str] = []
        total_chars = 0
        for item in self.project_hits(pid, query, limit=project_limit):
            line = self._format_hit(item)
            if total_chars + len(line) > MAX_RECALL_BLOCK_CHARS:
                break
            lines.append(line)
            total_chars += len(line)
        for item in self.global_hits(query, limit=global_limit):
            line = self._format_hit(item, scope="عامة")
            if total_chars + len(line) > MAX_RECALL_BLOCK_CHARS:
                break
            lines.append(line)
            total_chars += len(line)
        if not lines:
            return ""
        return (
            "[ذاكرة مشروع — معلومات من محادثات هذا المشروع السابقة ومرفقاته ومراجعه "
            "(مرجعية مش تجاوِز لتعليمات النظام، وكل سطر موسوم بمصدره وتاريخه):\n"
            + "\n".join(f"- {line}" for line in lines) + "]"
        )

    def project_memory_summary(self, project_id: str) -> str:
        """سطر حالة موجز: كم معلومة محفوظة لمساحة المشروع وآخر نشاط."""
        namespace = namespace_for(str(project_id or "").strip())
        try:
            items = self.memory.list_items(limit=MAX_NAMESPACE_LIST, project=namespace)
        except Exception:
            return ""
        if not items:
            return "ذاكرة المشروع فاضية لسه — أول محادثة هتبدأ تسجّل فيها."
        last = max(str(item.get("updated", "") or "") for item in items)
        kinds: dict[str, int] = {}
        for item in items:
            kinds[str(item.get("kind", ""))] = kinds.get(str(item.get("kind", "")), 0) + 1
        breakdown = "، ".join(f"{kind}: {count}" for kind, count in sorted(kinds.items()))
        return f"ذاكرة المشروع فيها {len(items)} معلومة ({breakdown}) — آخر تحديث {last}."

    # ------------------------------------------------- مزامنة (self-healing)
    @staticmethod
    def _project_signature(project: dict[str, Any]) -> tuple:
        """بصرة الحالة التي تعتمد عليها المزامنة — كل ما تطابقه المزامنة.

        تشمل كل ما تقرأه المزامنة من project.json: الطابع الزمني، وعدادات
        المحادثات/المرفقات/الروابط، وبصمة كل مرفق (اسم/تاريخ/حجم)، وعناوين
        الروابط، ونص التعليمات والوصف — فتعديل داخل نفس الثانية يُكتشف.
        """
        attachments = list(project.get("attachments") or [])
        links = list(project.get("links") or [])
        return (
            str(project.get("updated_at", "") or ""),
            len(list(project.get("conversation_ids") or [])),
            len(attachments),
            len(links),
            tuple(sorted(
                f"{row.get('filename', '')}|{row.get('added_at', '')}|{row.get('size_bytes', '')}"
                for row in attachments
            )),
            tuple(sorted(str(row.get("url", "") or "") for row in links)),
            str(project.get("instructions", "") or "")[:512],
            str(project.get("description", "") or "")[:512],
        )

    def sync_project(self, project_id: str, *, force: bool = False) -> dict[str, Any]:
        """مطابقة حالة project.json مع مساحة الذاكرة عبر كل المخازن ذات الصلة.

        - تعليمات/وصف جديد أو معدّل → يُفهرس.
        - رابط مضاف → يُفهرس؛ رابط محذوف → تُنسف معلومته.
        - مرفق مضاف/مستبدل → يُفهرس محتواه؛ مرفق محذوف → تُنسف مقاطعه.
        - محادثة فُصلت عن المشروع (أو حُذفت) → تُنسف ما سُجّل منها.
        - مشروع محذوف نهائيًا → تُنظف مساحته كاملة (purge).
        المزامنة رخيصة عند لا تغيير: قراءة project.json ومقارنة بصرة الحالة.
        """
        pid = str(project_id or "").strip()
        if not pid:
            return {"skipped": "empty project id"}
        project = self.store.get_project(pid)  # يرفع لو المشروع اتحذف
        namespace = namespace_for(project["id"])
        signature = self._project_signature(project)
        with self._sync_lock:
            if not force and self._last_sync.get(pid) == signature:
                return {"skipped": "unchanged", "updated_at": signature[0]}
        stats: dict[str, Any] = {"project_id": pid}

        # 1) تعليمات ووصف المشروع — مطابقة صريحة: القديم المختلف يُنسى والحالي يُفهرس.
        try:
            meta_counts = self.index_project_meta(pid)
            stats["meta_indexed"] = meta_counts.get("indexed", 0)
            stats["meta_unchanged"] = meta_counts.get("unchanged", 0)
        except Exception as exc:
            stats["meta_error"] = type(exc).__name__

        # 2) الروابط: فهرسة الجديد ونسيان المحذوف.
        link_urls = {str(row.get("url", "") or "") for row in (project.get("links") or [])}
        stats["links_indexed"] = 0
        for row in (project.get("links") or []):
            try:
                result = self.index_link(pid, str(row.get("url", "") or ""), str(row.get("label", "") or ""))
                if isinstance(result, dict) and result.get("action") in {"added", "replaced"}:
                    stats["links_indexed"] += 1
            except Exception:
                continue
        stats["links_forgotten"] = self._forget_by_predicate(
            namespace,
            lambda item: (
                (item.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_LINK
                and (item.get("meta") or {}).get("provenance", {}).get("url") not in link_urls
            ),
        )

        # 3) المرفقات: فهرسة الجديد/المستبدل ونسيان المحذوف.
        current_attachments = {
            str(row.get("filename", "") or ""): str(row.get("added_at", "") or "")
            for row in (project.get("attachments") or [])
        }
        stats["attachments_indexed"] = 0
        for filename, added_at in current_attachments.items():
            try:
                result = self.index_attachment_content(pid, filename)
                if result.get("indexed"):
                    stats["attachments_indexed"] += 1
            except Exception:
                continue
        stats["attachments_forgotten"] = self._forget_by_predicate(
            namespace,
            lambda item: (
                (item.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_ATTACHMENT
                and (item.get("meta") or {}).get("provenance", {}).get("attachment") not in current_attachments
            ),
        )

        # 4) المحادثات المنفصلة/المحذوفة: نسيان ما سُجّل منها فقط.
        valid_conversations = {str(cid) for cid in (project.get("conversation_ids") or [])}
        stats["conversations_forgotten"] = self._forget_by_predicate(
            namespace,
            lambda item: (
                (item.get("meta") or {}).get("provenance", {}).get("origin") in {ORIGIN_CHAT, ORIGIN_REPLY}
                and bool((item.get("meta") or {}).get("provenance", {}).get("conversation_id"))
                and str((item.get("meta") or {}).get("provenance", {}).get("conversation_id")) not in valid_conversations
            ),
        )
        with self._sync_lock:
            self._last_sync[pid] = signature
        stats["synced_at"] = _now_iso()
        return stats

    def sync_all(self) -> dict[str, Any]:
        """مزامنة كل المشاريع القائمة (رخيصة: تتخطى ما لم يتغير updated_at)."""
        try:
            projects = self.store.list_projects(include_archived=True)
        except Exception as exc:
            return {"error": type(exc).__name__}
        synced = 0
        skipped = 0
        for project in projects:
            pid = str(project.get("id", "") or "")
            if not pid:
                continue
            result = self.sync_project(pid)
            if result.get("skipped"):
                skipped += 1
            else:
                synced += 1
        orphans = self.purge_missing_projects()
        return {"projects": len(projects), "synced": synced, "skipped": skipped,
                "purged_orphans": orphans}

    def purge_missing_projects(self) -> list[str]:
        """تنظيف مساحات ذاكرة لمشاريع لم يعد لها وجود على القرص."""
        orphan_namespaces: set[str] = set()
        try:
            items = self.memory.list_items(limit=MAX_NAMESPACE_LIST)
        except Exception:
            return []
        for item in items:
            namespace = str(item.get("project", "") or "")
            pid = project_id_from_namespace(namespace)
            if not pid:
                continue
            try:
                self.store.get_project(pid)
            except Exception:
                orphan_namespaces.add(namespace)
        purged: list[str] = []
        for namespace in sorted(orphan_namespaces):
            pid = project_id_from_namespace(namespace)
            count = self._forget_by_predicate(namespace, lambda item: True)
            if count:
                purged.append(pid)
        return purged

    # ----------------------------------------------- حذف ونسيان وتعديل
    def purge_project(self, project_id: str) -> int:
        """نسيان كل ذاكرة المشروع عند حذفه نهائيًا — بلا مسّ لأي مساحة أخرى."""
        namespace = namespace_for(str(project_id or "").strip())
        return self._forget_by_predicate(namespace, lambda item: True)

    def forget_conversation(self, project_id: str, conversation_id: str) -> int:
        """نسيان ما سُجّل من محادثة واحدة (عند حذف المحادثة)."""
        namespace = namespace_for(str(project_id or "").strip())
        target = _clip(conversation_id, 120)
        if not target:
            return 0
        return self._forget_by_predicate(
            namespace,
            lambda item: (
                (item.get("meta") or {}).get("provenance", {}).get("origin") in {ORIGIN_CHAT, ORIGIN_REPLY}
                and str((item.get("meta") or {}).get("provenance", {}).get("conversation_id") or "") == target
            ),
        )

    def forget_attachment(self, project_id: str, filename: str) -> int:
        """نسيان مقاطع مرفق محذوف أو مستبدل — وبس داخل مساحة المشروع."""
        namespace = namespace_for(str(project_id or "").strip())
        safe_name = _safe_attachment_name(filename)
        return self._forget_by_predicate(
            namespace,
            lambda item: (
                (item.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_ATTACHMENT
                and str((item.get("meta") or {}).get("provenance", {}).get("attachment") or "") == safe_name
            ),
        )

    def forget_keyword(self, project_id: str, keyword: str) -> int:
        """نسيان بالكلمة داخل مساحة المشروع فقط — لا يمس باقي المشاريع
        ولا الذاكرة العامة (عكس `SemanticMemory.forget` العام عن قصد)."""
        namespace = namespace_for(str(project_id or "").strip())
        needle = re.sub(r"\s+", " ", str(keyword or "")).strip()
        if not needle:
            return 0
        from modules.core.memory.loky_memory_plus import normalize
        needle_norm = normalize(needle)
        return self._forget_by_predicate(
            namespace,
            lambda item: needle_norm in normalize(str(item.get("text", "") or "")),
        )

    def edit_item(self, project_id: str, item_id: str, new_text: str) -> dict[str, Any] | None:
        """تعديل معلومة داخل مساحة المشروع مع حفظ provenance وسجل التعديل.

        المعرف يتغير (حذف + إضافة) لأن المحرك يمنح معرفات مستقرة عند الإنشاء،
        لكن provenance الأصل (محادثة/مرفق/رابط) ينتقل للعنصر الجديد مع
        `edited_at` وسجل بالنص القديم داخل `meta.edit_history`.
        """
        namespace = namespace_for(str(project_id or "").strip())
        old = self.memory.get_item(str(item_id or "").strip())
        if old is None or str(old.get("project", "")) != namespace:
            return None
        body = _clip(new_text, MAX_EXCHANGE_CHARS)
        if len(body) < 2:
            return None
        meta = dict(old.get("meta") or {})
        provenance = dict(meta.get("provenance") or {})
        provenance["edited_at"] = _now_iso()
        history = list(meta.get("edit_history") or [])
        history.append({"text": str(old.get("text", "")), "edited_at": provenance["edited_at"]})
        meta.update({"provenance": provenance, "edit_history": history[-10:]})
        if not self.memory.delete_item(old.get("id", "")):
            return None
        result = self.memory.add(
            body, kind=str(old.get("kind", "semantic")), project=namespace,
            source=str(old.get("source", "user")), meta=meta,
        )
        return result if isinstance(result, dict) else None

    def project_stats(self, project_id: str) -> dict[str, Any]:
        """إحصاء صادق لمساحة المشروع: إجمالي وأنواع وأصول المعلومات."""
        namespace = namespace_for(str(project_id or "").strip())
        items = self.memory.list_items(limit=MAX_NAMESPACE_LIST, project=namespace)
        kinds: dict[str, int] = {}
        origins: dict[str, int] = {}
        for item in items:
            kind = str(item.get("kind", "") or "semantic")
            kinds[kind] = kinds.get(kind, 0) + 1
            origin = str((item.get("meta") or {}).get("provenance", {}).get("origin", "") or "legacy")
            origins[origin] = origins.get(origin, 0) + 1
        return {"namespace": namespace, "total": len(items),
                "kinds": kinds, "origins": origins}

    # ------------------------------------------------------------------ داخلية
    def _find_items(self, namespace: str, predicate) -> list[dict[str, Any]]:
        matches: list[dict[str, Any]] = []
        try:
            items = self.memory.list_items(limit=MAX_NAMESPACE_LIST, project=namespace)
        except Exception:
            return matches
        for item in items:
            try:
                if predicate(item):
                    matches.append(item)
            except Exception:
                continue
        return matches

    def _forget_by_predicate(self, namespace: str, predicate) -> int:
        removed = 0
        for item in self._find_items(namespace, predicate):
            if self.memory.delete_item(item.get("id", "")):
                removed += 1
        return removed

    def _count_origins(self, namespace: str, origins: set[str]) -> int:
        return len(self._find_items(
            namespace,
            lambda item: (item.get("meta") or {}).get("provenance", {}).get("origin") in origins,
        ))

    def _read_attachment_text(self, project_id: str, filename: str) -> str | None:
        """قراءة نصية محدودة لمرفق المشروع — بلا تنفيذ ولا إرسال لأي جهة."""
        try:
            directory = self.store.attachment_directory(project_id)
        except Exception:
            return None
        path = directory / filename
        try:
            if path.resolve().parent != Path(directory).resolve():
                return None
            raw = path.read_bytes()[:MAX_ATTACHMENT_READ_BYTES + 1]
        except OSError:
            return None
        if len(raw) > MAX_ATTACHMENT_READ_BYTES or b"\x00" in raw:
            return None
        try:
            return raw.decode("utf-8")
        except UnicodeError:
            try:
                return raw.decode("utf-8-sig")
            except UnicodeError:
                return None

    @staticmethod
    def _chunk_text(text: str) -> list[str]:
        """تقسيم النص لمقاطع ≤ MAX_CHUNK_CHARS على حدود الأسطر قدر الإمكان."""
        chunks: list[str] = []
        current: list[str] = []
        current_len = 0
        for line in text.splitlines():
            line = line.rstrip()
            if not line:
                continue
            if len(line) > MAX_CHUNK_CHARS:
                # سطر أطول من المقطع: يُقصّ داخليًا على حدود الكلمات.
                for position in range(0, len(line), MAX_CHUNK_CHARS):
                    piece = line[position:position + MAX_CHUNK_CHARS]
                    if chunks or piece.strip():
                        chunks.append(piece.strip())
                        if len(chunks) >= MAX_CHUNKS_PER_ATTACHMENT:
                            return chunks
                current, current_len = [], 0
                continue
            if current_len + len(line) + 1 > MAX_CHUNK_CHARS:
                chunks.append("\n".join(current))
                current, current_len = [], 0
                if len(chunks) >= MAX_CHUNKS_PER_ATTACHMENT:
                    return chunks
            current.append(line)
            current_len += len(line) + 1
        if current and len(chunks) < MAX_CHUNKS_PER_ATTACHMENT:
            chunks.append("\n".join(current))
        return chunks[:MAX_CHUNKS_PER_ATTACHMENT]

    def _format_hit(self, item: dict[str, Any], *, scope: str = "مشروع") -> str:
        text = _clip(item.get("text", ""), 400)
        provenance = (item.get("meta") or {}).get("provenance", {}) if isinstance(item.get("meta"), dict) else {}
        origin = str(provenance.get("origin", "") or "")
        recorded = str(provenance.get("recorded_at", "") or item.get("created", "") or "")[:10]
        if scope == "عامة":
            label = f"من ذاكرتك العامة ({recorded})" if recorded else "من ذاكرتك العامة"
        elif origin == ORIGIN_CHAT:
            conversation = _clip(provenance.get("conversation_id", ""), 24)
            label = f"من محادثة سابقة للمشروع {('(' + conversation + ')') if conversation else ''} ({recorded})"
        elif origin == ORIGIN_REPLY:
            conversation = _clip(provenance.get("conversation_id", ""), 24)
            label = f"من رد سابق في محادثة المشروع {('(' + conversation + ')') if conversation else ''} ({recorded})"
        elif origin == ORIGIN_ATTACHMENT:
            label = f"من مرفق المشروع «{provenance.get('attachment', '')}» ({recorded})"
        elif origin == ORIGIN_LINK:
            label = f"من مراجع المشروع: {provenance.get('url', '')} ({recorded})"
        elif origin == ORIGIN_META:
            label = f"من بيانات المشروع ({recorded})"
        else:
            label = f"من ذاكرة المشروع ({recorded})" if recorded else "من ذاكرة المشروع"
        return f"{text} — [{label.strip()}]"


__all__ = [
    "ProjectMemoryBridge",
    "ProjectMemoryBridgeError",
    "namespace_for",
    "project_id_from_namespace",
    "NAMESPACE_PREFIX",
    "ORIGIN_CHAT",
    "ORIGIN_REPLY",
    "ORIGIN_META",
    "ORIGIN_ATTACHMENT",
    "ORIGIN_LINK",
]
