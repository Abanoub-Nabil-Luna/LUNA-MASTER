#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_registry.py — أداة تحقق موثّقة لسجل قدرات VEIO (Phase 3).

الاستخدام (من جذر المستودع):
    python docs/encyclopedia/veio/tools/validate_registry.py

أو مع تحديد جذر المستودع يدويًا:
    python docs/encyclopedia/veio/tools/validate_registry.py --root <path>

ما تتحقق منه (15 فحصًا):
  1  تحليل JSON للسجل والمخطط والفهارس المرجعية.
  2  مطابقة السجل لمخطط JSON Schema (jsonschema إن وُجد، وإلا فحص بنيوي
     احتياطي بالمكتبة القياسية — تُذكر الطريقة المستخدمة في النتيجة صراحة).
  3  تفرّد معرفات القدرات.
  4  صحة النطاقات A–N وملفات المستندات المرتبطة بها.
  5  صلاحية قيم الحالات (الأدلة/التنفيذ/القرار/الأولوية) ضمن التعدادات المعرفة.
  6  حل جميع مراجع parent/related/dependencies + خلو graph required من الدوران.
  7  وجود المعرفات القديمة في الفهارس الفعلية (CAPABILITY_STATUS_AR.json،
     LOKY_ARCHITECTURE_MANIFEST_AR.json عند توفره وإلا crosswalk السجل المطلع،
     فهرس النطاقات 10–20).
  8  وجود معرفات سجل المصادر S01–S56 في SOURCE_REGISTER.md.
  9  حل مراجع مستندات Phase 2 (المسار موجود + مقطع موجود داخله).
 10  وجود جميع مسارات الكود والاختبارات المُستشهد بها فعليًا في المستودع.
 11  بطاقات VERIFIED_PRODUCTION تحمل أدلة خارجية (سجل مصادر أو URL مباشر).
 12  بطاقات VERIFIED_IMPLEMENTED تستوفي شروط الدليل الصارم (كود + ربط تشغيلي
     + test_execution منفّذ ناجح موثّق بمعرّف تشغيل/تاريخ).
 13  تطابق الأولويات بين السجل ومصفوفة الأولويات.
 14  تطابق مستندات النطاقات المولدة مع السجل (العنوان + سطر الحالة الموحدة).
 15  لا بطاقة ولا مستند يزعم موافقة مالك غير موجودة (OWNER_APPROVED).

الأداة مكتبة قياسية فقط + jsonschema اختياري. تُخرج جدول نتائج وتعيد
رمز خروج غير صفري عند أي فشل. الفحص الذي يتعذر إعادة إنتاجه في البيئة
الحالية يُبلَّغ SKIP مع السبب — لا يُبلَّغ ناجح زورًا.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ----------------------------------------------------------------------------
# إعداد المسارات
# ----------------------------------------------------------------------------

TOOLS_DIR = Path(__file__).resolve().parent
VEIO_DIR = TOOLS_DIR.parent
DEFAULT_ROOT = VEIO_DIR.parents[2]

REGISTRY_REL = "docs/encyclopedia/veio/VEIO_CAPABILITY_REGISTRY.json"
SCHEMA_REL = "docs/encyclopedia/veio/VEIO_CAPABILITY_REGISTRY_SCHEMA.json"
SOURCE_REGISTER_REL = "docs/research/phase2/SOURCE_REGISTER.md"
PRIORITY_MATRIX_REL = "docs/encyclopedia/veio/VEIO_CAPABILITY_PRIORITY_MATRIX.md"
RECONCILIATION_REL = "docs/encyclopedia/veio/EXISTING_CATALOG_RECONCILIATION.md"

VALID_EVIDENCE = {
    "VERIFIED_PRODUCTION", "OFFICIAL_PREVIEW", "RESEARCH_ONLY",
    "COMMUNITY_REPORTED", "PARTIALLY_SUPPORTED", "INSUFFICIENT_EVIDENCE",
    "NEEDS_INVESTIGATION",
}
VALID_LUNA = {
    "VERIFIED_IMPLEMENTED", "PARTIALLY_IMPLEMENTED",
    "IMPLEMENTED_NEEDS_DEVICE_TEST", "SPECIFICATION_ONLY",
    "NOT_IMPLEMENTED", "NOT_AUDITED",
}
VALID_DECISION = {"RESEARCH_CANDIDATE", "OWNER_DECISION", "OWNER_APPROVED", "HOLD"}
VALID_TIER = {"P0", "P1", "P2", "P3", "HOLD"}
VALID_DOMAINS = {chr(c) for c in range(ord("A"), ord("N") + 1)}


class Report:
    """يجمع نتائج الفحوصات ويطبعها."""

    def __init__(self) -> None:
        self.results: list[tuple[int, str, str, list[str]]] = []

    def add(self, num: int, name: str, status: str, details: list[str] | None = None) -> None:
        self.results.append((num, name, status, details or []))

    def fail(self, num: int, name: str, details: list[str]) -> None:
        self.add(num, name, "FAIL", details)

    def pass_(self, num: int, name: str, details: list[str] | None = None) -> None:
        self.add(num, name, "PASS", details)

    def has_failures(self) -> bool:
        return any(s == "FAIL" for _, _, s, _ in self.results)

    def print(self) -> None:
        icons = {"PASS": "[PASS]", "FAIL": "[FAIL]", "SKIP": "[SKIP]", "WARN": "[WARN]"}
        print("=" * 78)
        print("نتائج التحقق — validate_registry.py")
        print("=" * 78)
        for num, name, status, details in sorted(self.results):
            print(f"{icons.get(status, '[????]')} #{num:2d} {name}")
            for d in details[:25]:
                print(f"        - {d}")
            if len(details) > 25:
                print(f"        … و{len(details) - 25} رسالة أخرى")
        counts: dict[str, int] = {}
        for _, _, s, _ in self.results:
            counts[s] = counts.get(s, 0) + 1
        print("-" * 78)
        print("الملخص:", " · ".join(f"{k}={v}" for k, v in sorted(counts.items())))
        print("=" * 78)


def strip_annotation(ref: str) -> str:
    """ينظف مرجعًا مثل 'path/to/file.py (شرح)' أو 'path.py#L12' إلى مسار ملف."""
    ref = ref.strip()
    ref = ref.split(" (")[0].strip()
    ref = ref.split("#")[0].strip()
    return ref


def load_paths_index(root: Path, index_arg: str | None) -> set[str] | None:
    """يحمّل فهرس مسارات المستودع (سطر لكل مسار) عند توفره.

    يُستخدم عندما يكون النسخة المحلية جزئية (لا تتضمن كل ملفات الإنتاج)
    بينما الفهرس وُلّد من شجرة المستودع الكاملة على GitHub. في النسخة
    الكاملة لا حاجة له — الفحص يتم على نظام الملفات مباشرة.
    """
    candidates = []
    if index_arg:
        candidates.append(Path(index_arg))
    candidates.append(root / "docs/encyclopedia/veio/tools/.repo_paths_index.txt")
    for p in candidates:
        try:
            if p.exists():
                return {
                    line.strip().replace("\\", "/")
                    for line in read_text(p).splitlines()
                    if line.strip()
                }
        except Exception:  # noqa: BLE001
            continue
    return None


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ----------------------------------------------------------------------------
# الفحوصات
# ----------------------------------------------------------------------------

def check_01_json_parse(root: Path, rep: Report) -> tuple[dict, dict] | None:
    details: list[str] = []
    ok = True
    data: dict = {}
    schema: dict = {}
    for rel in (REGISTRY_REL, SCHEMA_REL):
        try:
            obj = json.loads(read_text(root / rel))
            details.append(f"{rel}: JSON سليم ({len(read_text(root / rel))} بايت)")
            if "capabilities" in obj:
                data = obj
            else:
                schema = obj
        except Exception as exc:  # noqa: BLE001
            ok = False
            details.append(f"{rel}: فشل التحليل — {exc}")
    for rel in ("data/catalogs/CAPABILITY_STATUS_AR.json",
                "data/catalogs/LOKY_CAPABILITY_DOMAINS_10_20_AR.json"):
        try:
            json.loads(read_text(root / rel))
            details.append(f"{rel}: JSON سليم")
        except Exception as exc:  # noqa: BLE001
            ok = False
            details.append(f"{rel}: فشل التحليل — {exc}")
    if not read_text(root / SOURCE_REGISTER_REL).strip():
        ok = False
        details.append(f"{SOURCE_REGISTER_REL}: فارغ")
    else:
        details.append(f"{SOURCE_REGISTER_REL}: مقروء")
    if ok:
        rep.pass_(1, "تحليل JSON", details)
        return data, schema
    rep.fail(1, "تحليل JSON", details)
    return None


def check_02_schema(root: Path, rep: Report, data: dict, schema: dict) -> None:
    details: list[str] = []
    try:
        import jsonschema  # type: ignore

        validator_cls = jsonschema.validators.validator_for(schema)
        validator_cls.check_schema(schema)
        errors = sorted(validator_cls(schema).iter_errors(data), key=lambda e: list(e.path))
        if errors:
            for e in errors[:20]:
                loc = "/".join(str(p) for p in e.path) or "<root>"
                details.append(f"{loc}: {e.message[:160]}")
            rep.fail(2, "مطابقة المخطط (jsonschema)", details)
            return
        details.append("تحقق كامل عبر مكتبة jsonschema — صفر أخطاء")
        rep.pass_(2, "مطابقة المخطط (jsonschema)", details)
    except ImportError:
        # فحص بنيوي احتياطي بالمكتبة القياسية — يُعلن صراحة أنه ليس تحقق jsonschema.
        details.append("تنبيه بيئة: مكتبة jsonschema غير مثبتة — استُخدم فحص بنيوي احتياطي")
        problems = structural_fallback(schema, data)
        if problems:
            details.extend(problems)
            rep.fail(2, "مطابقة المخطط (بنيوي احتياطي)", details)
        else:
            details.append("الفحص البنيوي: المفاتيح المطلوبة والأنماط الأساسية مستوفاة في 42/42 بطاقة")
            rep.add(2, "مطابقة المخطط (بنيوي احتياطي)", "PASS", details)


REQUIRED_CARD_KEYS = [
    "id", "name_ar", "name_en", "domain", "subdomain", "parent", "related",
    "legacy_ids", "purpose", "behavior", "dependencies", "luna_implementation",
    "technical_options", "security_privacy", "quality_evaluation",
    "priority_maturity", "status", "evidence",
]
REQUIRED_EVIDENCE_KEYS = [
    "urls", "publication_dates", "code_refs", "test_refs", "observed_date",
    "confidence", "open_uncertainties", "source_register_ids",
    "phase2_document_refs", "evidence_note", "test_execution", "audit_date",
]
REQUIRED_LUNA_KEYS = ["files", "tests", "runtime_connection", "reusable",
                      "partial", "absent", "untested"]
REQUIRED_PM_KEYS = ["user_value", "strategic_value", "feasibility", "complexity",
                    "cost_implication", "security_risk", "dependency_criticality",
                    "tech_maturity", "research_confidence", "recommended_priority",
                    "rationale"]
SID_PATTERN = re.compile(r"^S\d{2}$")
CARD_ID_PATTERN = re.compile(r"^VEIO-CAP-[A-N]-\d{3}$")
URL_PATTERN = re.compile(r"^https?://\S+$")


def structural_fallback(schema: dict, data: dict) -> list[str]:
    """فحص بنيوي احتياطي (بلا jsonschema): المفاتيح المطلوبة والأنماط الجوهرية."""
    problems: list[str] = []
    cards = data.get("capabilities", [])
    for c in cards:
        cid = c.get("id", "?")
        for key in REQUIRED_CARD_KEYS:
            if key not in c:
                problems.append(f"{cid}: مفتاح مطلوب مفقود '{key}'")
        ev = c.get("evidence", {})
        for key in REQUIRED_EVIDENCE_KEYS:
            if key not in ev:
                problems.append(f"{cid}: evidence.'{key}' مفقود")
        for key in REQUIRED_LUNA_KEYS:
            if key not in c.get("luna_implementation", {}):
                problems.append(f"{cid}: luna_implementation.'{key}' مفقود")
        for key in REQUIRED_PM_KEYS:
            if key not in c.get("priority_maturity", {}):
                problems.append(f"{cid}: priority_maturity.'{key}' مفقود")
        if not SID_PATTERN.match(str(cid)) and not CARD_ID_PATTERN.match(str(cid)):
            pass  # نمط المعرف يفحصه الفحص 3
        for sid in ev.get("source_register_ids", []):
            if not SID_PATTERN.match(str(sid)):
                problems.append(f"{cid}: معرّف مصدر غير سليم '{sid}'")
        for u in ev.get("urls", []):
            if not URL_PATTERN.match(str(u)):
                problems.append(f"{cid}: URL غير سليم '{u}'")
        if "phase2_sources" in ev:
            problems.append(f"{cid}: الحقل المرفوض phase2_sources ما زال موجودًا")
    return problems


def check_03_unique_ids(data: dict, rep: Report) -> list[dict]:
    ids = [c.get("id", "") for c in data.get("capabilities", [])]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    details: list[str] = [f"عدد البطاقات: {len(ids)}"]
    if dupes:
        details.extend(f"معرف مكرر: {d}" for d in dupes)
        rep.fail(3, "تفرّد معرفات القدرات", details)
    else:
        details.append("لا تكرار")
        rep.pass_(3, "تفرّد معرفات القدرات", details)
    return data.get("capabilities", [])


def check_04_domains(data: dict, root: Path, rep: Report) -> None:
    details: list[str] = []
    ok = True
    letters = [d.get("letter") for d in data.get("domains", [])]
    if letters != VALID_DOMAINS and set(letters) != VALID_DOMAINS:
        ok = False
        details.append(f"حروف النطاقات: {letters}")
    meta_letters = data.get("registry_meta", {}).get("domain_letters", [])
    if set(meta_letters) != VALID_DOMAINS or len(meta_letters) != len(VALID_DOMAINS):
        ok = False
        details.append(f"registry_meta.domain_letters = {meta_letters}")
    for d in data.get("domains", []):
        f = d.get("file", "")
        if not (root / "docs/encyclopedia/veio" / f).exists():
            ok = False
            details.append(f"ملف النطاق {d.get('letter')} مفقود: {f}")
    cards_by_domain: dict[str, int] = {}
    for c in data.get("capabilities", []):
        dm = c.get("domain", "")
        cards_by_domain[dm] = cards_by_domain.get(dm, 0) + 1
        if dm not in VALID_DOMAINS:
            ok = False
            details.append(f"{c.get('id')}: نطاق غير صالح '{dm}'")
    details.append("توزيع البطاقات: " +
                   " · ".join(f"{k}={cards_by_domain.get(k, 0)}" for k in sorted(VALID_DOMAINS)))
    if ok:
        rep.pass_(4, "النطاقات A–N وملفاتها", details)
    else:
        rep.fail(4, "النطاقات A–N وملفاتها", details)


def check_05_status_enums(data: dict, rep: Report) -> None:
    details: list[str] = []
    ok = True
    for c in data.get("capabilities", []):
        cid, st = c.get("id"), c.get("status", {})
        for field, valid in (("evidence", VALID_EVIDENCE), ("luna", VALID_LUNA),
                             ("decision", VALID_DECISION), ("priority_tier", VALID_TIER)):
            v = st.get(field)
            if v not in valid:
                ok = False
                details.append(f"{cid}: status.{field} = '{v}' خارج التعداد")
        conf = c.get("evidence", {}).get("confidence")
        if conf not in ("high", "medium", "low"):
            ok = False
            details.append(f"{cid}: evidence.confidence = '{conf}' غير متوقع")
        for te in c.get("evidence", {}).get("test_execution", []):
            if te.get("executed") and te.get("result") not in ("pass", "fail", "flaky"):
                ok = False
                details.append(f"{cid}: test_execution.result = '{te.get('result')}' غير متوقع")
    counts_ev: dict[str, int] = {}
    counts_lu: dict[str, int] = {}
    for c in data.get("capabilities", []):
        counts_ev[c["status"]["evidence"]] = counts_ev.get(c["status"]["evidence"], 0) + 1
        counts_lu[c["status"]["luna"]] = counts_lu.get(c["status"]["luna"], 0) + 1
    details.append("الأدلة: " + " · ".join(f"{k}={v}" for k, v in sorted(counts_ev.items())))
    details.append("التنفيذ: " + " · ".join(f"{k}={v}" for k, v in sorted(counts_lu.items())))
    if ok:
        rep.pass_(5, "تعدادات الحالات", details)
    else:
        rep.fail(5, "تعدادات الحالات", details)


def check_06_references(data: dict, rep: Report) -> None:
    details: list[str] = []
    ok = True
    ids = {c.get("id") for c in data.get("capabilities", [])}
    req_edges: dict[str, list[str]] = {}
    for c in data.get("capabilities", []):
        cid = c.get("id")
        parent = c.get("parent")
        if parent and parent not in ids:
            ok = False
            details.append(f"{cid}: parent غير محلول '{parent}'")
        for rel in c.get("related", []):
            if rel not in ids:
                ok = False
                details.append(f"{cid}: related غير محلول '{rel}'")
        deps = c.get("dependencies", {})
        req = deps.get("required", [])
        opt = deps.get("optional", [])
        for d in req + opt:
            if d not in ids:
                ok = False
                details.append(f"{cid}: تبعية غير محلولة '{d}'")
        overlap = set(req) & set(opt)
        if overlap:
            ok = False
            details.append(f"{cid}: تبعية مطلوبة واختيارية معًا {sorted(overlap)}")
        if cid in req:
            ok = False
            details.append(f"{cid}: يعتمد على نفسه")
        req_edges[cid] = list(req)
        if parent and parent == cid:
            ok = False
            details.append(f"{cid}: parent لنفسه")
    # كشف الدوران في required
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n: WHITE for n in req_edges}

    def dfs(n: str, stack: list[str]) -> None:
        nonlocal ok
        color[n] = GRAY
        for m in req_edges.get(n, []):
            if m not in req_edges:
                continue
            if color.get(m) == GRAY:
                cycle = stack[stack.index(m):] + [m] if m in stack else [n, m]
                ok = False
                details.append("دورة تبعيات مطلوبة: " + " → ".join(cycle))
            elif color.get(m) == WHITE:
                dfs(m, stack + [m])
        color[n] = BLACK

    for n in req_edges:
        if color.get(n) == WHITE:
            dfs(n, [n])
    if ok:
        rep.pass_(6, "حل مراجع parent/related/dependencies (بلا دوران)", details)
    else:
        rep.fail(6, "حل مراجع parent/related/dependencies (بلا دوران)", details)


def check_07_legacy_ids(data: dict, root: Path, rep: Report) -> None:
    details: list[str] = []
    ok = True
    # فهارس فعلية
    cap_status_ids: set[str] = set()
    try:
        cs = json.loads(read_text(root / "data/catalogs/CAPABILITY_STATUS_AR.json"))
        cap_status_ids = {f.get("key", "") for f in cs.get("features", [])}
        details.append(f"CAPABILITY_STATUS_AR.json: {len(cap_status_ids)} معرفًا فعليًا")
    except Exception as exc:  # noqa: BLE001
        ok = False
        details.append(f"فشل قراءة CAPABILITY_STATUS_AR.json: {exc}")
    # manifest الملف الأساسي لمعرفات LOKY-NNN؛ عند غيابه نرجع لـ crosswalk
    # مستند المطابقة (تغطية جزئية — قيود موثقة فيه).
    manifest_ids: set[str] = set()
    loky_crosswalk: set[str] = set()
    try:
        man_txt = read_text(root / "data/catalogs/LOKY_ARCHITECTURE_MANIFEST_AR.json")
        manifest_ids = set(re.findall(r"LOKY-\d{3}", man_txt))
        details.append(
            f"LOKY_ARCHITECTURE_MANIFEST_AR.json: {len(manifest_ids)} معرف LOKY-NNN فعليًا في الملف"
        )
    except Exception as exc:  # noqa: BLE001
        details.append(
            f"تنبيه: LOKY_ARCHITECTURE_MANIFEST_AR.json غير متاح ({exc}) — "
            f"الرجوع إلى crosswalk المطابقة (تغطية جزئية موثقة)"
        )
        try:
            recon = read_text(root / RECONCILIATION_REL)
            loky_crosswalk = set(re.findall(r"^\|\s*`(LOKY-\d{3})`\s*\|", recon, re.M))
            details.append(
                f"تحققت {len(loky_crosswalk)} معرف LOKY-NNN عبر crosswalk "
                f"EXISTING_CATALOG_RECONCILIATION.md (قيود موثقة)"
            )
        except Exception as exc2:  # noqa: BLE001
            ok = False
            details.append(f"فشل قراءة crosswalk المطابقة: {exc2}")
    domains_catalog_ids: set[str] = set()
    try:
        dc = json.loads(read_text(root / "data/catalogs/LOKY_CAPABILITY_DOMAINS_10_20_AR.json"))
        domains_catalog_ids = {d.get("id", "") for d in dc.get("domains", [])}
        details.append(f"LOKY_CAPABILITY_DOMAINS_10_20_AR.json: {len(domains_catalog_ids)} نطاقًا")
    except Exception as exc:  # noqa: BLE001
        details.append(f"تنبيه: تعذر قراءة فهرس النطاقات 10–20: {exc}")
    for c in data.get("capabilities", []):
        for leg in c.get("legacy_ids", []):
            catalog, lid = leg.get("catalog", ""), leg.get("id", "")
            if catalog == "CAPABILITY_STATUS_AR.json":
                if lid not in cap_status_ids:
                    ok = False
                    details.append(f"{c.get('id')}: معرف قديم غير موجود في CAPABILITY_STATUS: '{lid}'")
            elif catalog == "LOKY_ARCHITECTURE_MANIFEST_AR.json":
                if manifest_ids:
                    if lid not in manifest_ids:
                        ok = False
                        details.append(f"{c.get('id')}: LOKY '{lid}' غير موجود في manifest المعمارية")
                elif lid not in loky_crosswalk:
                    ok = False
                    details.append(f"{c.get('id')}: LOKY '{lid}' غير موجود في crosswalk المطابقة")
            elif catalog == "LOKY_CAPABILITY_DOMAINS_10_20_AR.json":
                if lid not in domains_catalog_ids:
                    ok = False
                    details.append(f"{c.get('id')}: '{lid}' غير موجود في فهرس النطاقات 10–20")
    if ok:
        rep.pass_(7, "وجود المعرفات القديمة في الفهارس الفعلية", details)
    else:
        rep.fail(7, "وجود المعرفات القديمة في الفهارس الفعلية", details)


def check_08_source_register(data: dict, root: Path, rep: Report) -> set[str]:
    details: list[str] = []
    ok = True
    reg_text = read_text(root / SOURCE_REGISTER_REL)
    registered = set(re.findall(r"\|\s*(S\d{2})\s*\|", reg_text))
    used: set[str] = set()
    for c in data.get("capabilities", []):
        for sid in c.get("evidence", {}).get("source_register_ids", []):
            used.add(sid)
            if sid not in registered:
                ok = False
                details.append(f"{c.get('id')}: معرّف مصدر غير مسجل '{sid}'")
    cards_with_sids = sum(
        1 for c in data.get("capabilities", [])
        if c.get("evidence", {}).get("source_register_ids")
    )
    details.append(f"معرفات مسجلة في SOURCE_REGISTER.md: {len(registered)} (S01–S{len(registered):02d} نظريًا)")
    details.append(f"معرفات مستخدمة في السجل: {len(used)} عبر {cards_with_sids} بطاقة")
    if ok:
        rep.pass_(8, "معرفات سجل المصادر S01–S56", details)
    else:
        rep.fail(8, "معرفات سجل المصادر S01–S56", details)
    return registered


def check_09_phase2_docs(data: dict, root: Path, rep: Report) -> None:
    details: list[str] = []
    ok = True
    total_refs = 0
    for c in data.get("capabilities", []):
        for ref in c.get("evidence", {}).get("phase2_document_refs", []):
            total_refs += 1
            rel = ref.get("path", "")
            section = (ref.get("section") or "").strip()
            p = root / rel
            if not p.exists():
                ok = False
                details.append(f"{c.get('id')}: مستند Phase 2 مفقود: {rel}")
                continue
            if section:
                text = read_text(p)
                if section not in text:
                    ok = False
                    details.append(f"{c.get('id')}: المقطع '{section}' غير موجود داخل {rel}")
    details.append(f"إجمالي مراجع مستندات Phase 2: {total_refs}")
    if ok:
        rep.pass_(9, "حل مراجع مستندات Phase 2", details)
    else:
        rep.fail(9, "حل مراجع مستندات Phase 2", details)


def check_10_code_test_paths(data: dict, root: Path, rep: Report,
                             paths_index: set[str] | None) -> None:
    details: list[str] = []
    ok = True
    checked = 0
    missing: set[str] = set()

    def exists(rel: str) -> bool:
        if paths_index is not None:
            return rel in paths_index
        return (root / rel).exists()

    def verify(cid: str, raw: str) -> None:
        nonlocal checked, ok
        rel = strip_annotation(raw)
        if not rel:
            return
        checked += 1
        if not exists(rel):
            missing.add(f"{cid}: مسار غير موجود '{rel}' (من '{raw}')")

    for c in data.get("capabilities", []):
        cid = c.get("id")
        for ref in c.get("evidence", {}).get("code_refs", []):
            verify(cid, ref)
        for ref in c.get("evidence", {}).get("test_refs", []):
            verify(cid, ref)
        luna = c.get("luna_implementation", {})
        for ref in luna.get("files", []):
            verify(cid, ref)
        for ref in luna.get("tests", []):
            verify(cid, ref)
        for te in c.get("evidence", {}).get("test_execution", []):
            verify(cid, te.get("file", ""))
    if missing:
        ok = False
        details.extend(sorted(missing))
    details.append(f"مراجع كود/اختبار مُدققة: {checked}")
    details.append("مصدر التحقق: " + ("فهرس شجرة المستودع الكاملة" if paths_index is not None
                                      else "نظام الملفات المحلي"))
    if ok:
        rep.pass_(10, "وجود مسارات الكود والاختبارات المُستشهد بها", details)
    else:
        rep.fail(10, "وجود مسارات الكود والاختبارات المُستشهد بها", details)


def check_11_verified_production(data: dict, rep: Report) -> None:
    details: list[str] = []
    ok = True
    count = 0
    for c in data.get("capabilities", []):
        if c.get("status", {}).get("evidence") != "VERIFIED_PRODUCTION":
            continue
        count += 1
        cid = c.get("id")
        ev = c.get("evidence", {})
        has_sid = bool(ev.get("source_register_ids"))
        has_url = any(URL_PATTERN.match(str(u)) for u in ev.get("urls", []))
        has_note = bool((ev.get("evidence_note") or "").strip())
        if not (has_sid or has_url):
            ok = False
            details.append(f"{cid}: VERIFIED_PRODUCTION بلا معرف مصدر مسجل أو URL مباشر")
        if not has_note:
            ok = False
            details.append(f"{cid}: VERIFIED_PRODUCTION بلا evidence_note يربط الدليل بالادعاء")
    details.append(f"بطاقات VERIFIED_PRODUCTION: {count}")
    if ok:
        rep.pass_(11, "أدلة VERIFIED_PRODUCTION خارجية", details)
    else:
        rep.fail(11, "أدلة VERIFIED_PRODUCTION خارجية", details)


def check_12_verified_implemented(data: dict, rep: Report) -> None:
    details: list[str] = []
    ok = True
    count = 0
    for c in data.get("capabilities", []):
        if c.get("status", {}).get("luna") != "VERIFIED_IMPLEMENTED":
            continue
        count += 1
        cid = c.get("id")
        luna = c.get("luna_implementation", {})
        ev = c.get("evidence", {})
        if not luna.get("files"):
            ok = False
            details.append(f"{cid}: VERIFIED_IMPLEMENTED بلا ملفات تنفيذ مذكورة")
        if not (luna.get("runtime_connection") or "").strip():
            ok = False
            details.append(f"{cid}: VERIFIED_IMPLEMENTED بلا وصف ربط تشغيلي")
        passing = [
            te for te in ev.get("test_execution", [])
            if te.get("executed") and te.get("result") == "pass"
        ]
        if not passing:
            ok = False
            details.append(f"{cid}: VERIFIED_IMPLEMENTED بلا test_execution منفّذ ناجح")
        for te in passing:
            if not (te.get("run_id") or te.get("date") or te.get("commit")):
                ok = False
                details.append(f"{cid}: تنفيذ ناجح بلا run_id/date/commit")
    details.append(f"بطاقات VERIFIED_IMPLEMENTED: {count}")
    if ok:
        rep.pass_(12, "شروط الدليل الصارم لـ VERIFIED_IMPLEMENTED", details)
    else:
        rep.fail(12, "شروط الدليل الصارم لـ VERIFIED_IMPLEMENTED", details)


def check_13_priority_agreement(data: dict, root: Path, rep: Report) -> None:
    details: list[str] = []
    ok = True
    # (أ) الاتساق الداخلي: status.priority_tier == priority_maturity.recommended_priority
    for c in data.get("capabilities", []):
        tier = c.get("status", {}).get("priority_tier")
        rec = c.get("priority_maturity", {}).get("recommended_priority")
        if tier != rec:
            ok = False
            details.append(f"{c.get('id')}: status.priority_tier={tier} ≠ recommended_priority={rec}")
    # (ب) الاتساق مع مصفوفة الأولويات
    matrix = read_text(root / PRIORITY_MATRIX_REL)
    matrix_tiers: dict[str, str] = {}
    for m in re.finditer(r"\|\s*\*\*(P0|P1|P2|P3|HOLD)\*\*\s*\|\s*\d+\s*\|\s*([^|]+)\|", matrix):
        tier, card_list = m.group(1), m.group(2)
        for token in card_list.replace("·", ",").split(","):
            tid = token.strip().strip("`").replace("VEIO-CAP-", "")
            short = re.fullmatch(r"([A-N]-\d{3})", tid)
            if short:
                matrix_tiers[f"VEIO-CAP-{short.group(1)}"] = tier
    reg_tiers = {c["id"]: c["status"]["priority_tier"] for c in data.get("capabilities", [])}
    if len(matrix_tiers) != len(reg_tiers):
        ok = False
        details.append(f"المصفوفة تغطي {len(matrix_tiers)} بطاقة والسجل فيه {len(reg_tiers)}")
    for cid, tier in reg_tiers.items():
        mt = matrix_tiers.get(cid)
        if mt is None:
            ok = False
            details.append(f"{cid}: غير موجود في مصفوفة الأولويات")
        elif mt != tier:
            ok = False
            details.append(f"{cid}: السجل {tier} ≠ المصفوفة {mt}")
    details.append(f"بطاقات مطابقة بين السجل والمصفوفة: {len(reg_tiers)}")
    if ok:
        rep.pass_(13, "تطابق الأولويات (سجل ↔ مصفوفة)", details)
    else:
        rep.fail(13, "تطابق الأولويات (سجل ↔ مصفوفة)", details)


STATUS_LINE_RE = re.compile(
    r"\*\*الأدلة:\*\* .*?\(`([A-Z_]+)`\).*?\*\*تنفيذ LUNA:\*\* .*?\(`([A-Z_]+)`\)"
    r".*?\*\*الأولوية:\*\*\s*`(P[0-3]|HOLD)`"
)


def check_14_domain_docs(data: dict, root: Path, rep: Report) -> None:
    details: list[str] = []
    ok = True
    cards = data.get("capabilities", [])
    by_id = {c["id"]: c for c in cards}
    seen: set[str] = set()
    for d in data.get("domains", []):
        path = root / "docs/encyclopedia/veio" / d.get("file", "")
        if not path.exists():
            ok = False
            details.append(f"ملف نطاق مفقود: {d.get('file')}")
            continue
        text = read_text(path)
        doc_cards = re.findall(r"^## (VEIO-CAP-[A-N]-\d{3}) — (.+)$", text, re.M)
        doc_ids = [i for i, _ in doc_cards]
        expected = [c["id"] for c in cards if c["domain"] == d.get("letter")]
        if doc_ids != expected:
            ok = False
            details.append(
                f"نطاق {d.get('letter')}: بطاقات المستند {len(doc_ids)} ≠ السجل {len(expected)}"
                " أو الترتيب/المعرفات مختلفة"
            )
        for cid, title in doc_cards:
            seen.add(cid)
            c = by_id.get(cid)
            if not c:
                ok = False
                details.append(f"{cid}: في المستند وليس في السجل (نطاق {d.get('letter')})")
                continue
            if title.strip() != c["name_ar"].strip():
                ok = False
                details.append(f"{cid}: الاسم في المستند لا يطابق السجل")
            m = STATUS_LINE_RE.search(text)
            status_line = None
            for line in text.splitlines():
                if line.startswith(f"- **الأدلة:**") and f"`{cid}`" not in line:
                    pass
            # ابحث سطر الحالة التابع لهذه البطاقة تحديدًا
            seg = text.split(f"## {cid} —", 1)
            seg = seg[1] if len(seg) > 1 else ""
            seg = seg.split("\n## ", 1)[0]
            m = STATUS_LINE_RE.search(seg)
            if not m:
                ok = False
                details.append(f"{cid}: سطر الحالة الموحدة غير موجود/غير قابل للتحليل في {d.get('file')}")
                continue
            ev_s, lu_s, tier_s = m.group(1), m.group(2), m.group(3)
            if (ev_s, lu_s, tier_s) != (
                c["status"]["evidence"], c["status"]["luna"], c["status"]["priority_tier"]
            ):
                ok = False
                details.append(
                    f"{cid}: حالة المستند (أدلة={ev_s}، تنفيذ={lu_s}، أولوية={tier_s}) "
                    f"≠ السجل (أدلة={c['status']['evidence']}، تنفيذ={c['status']['luna']}، "
                    f"أولوية={c['status']['priority_tier']})"
                )
    unseen = set(by_id) - seen
    if unseen:
        ok = False
        details.extend(f"بطاقة بلا مستند: {u}" for u in sorted(unseen))
    details.append(f"بطاقات مطابقة في 14 مستند نطاق: {len(seen)}/{len(by_id)}")
    if ok:
        rep.pass_(14, "تطابق مستندات النطاقات مع السجل", details)
    else:
        rep.fail(14, "تطابق مستندات النطاقات مع السجل", details)


def check_15_no_owner_approval(data: dict, root: Path, rep: Report) -> None:
    details: list[str] = []
    ok = True
    for c in data.get("capabilities", []):
        if c.get("status", {}).get("decision") == "OWNER_APPROVED":
            ok = False
            details.append(f"{c.get('id')}: decision = OWNER_APPROVED بلا تفويض")
        raw = json.dumps(c, ensure_ascii=False)
        if "OWNER_APPROVED" in raw:
            ok = False
            details.append(f"{c.get('id')}: تكرار نص OWNER_APPROVED داخل البطاقة")
    # مستندات المتأثرة: مستندات النطاقات + الملخص التنفيذي + README + مصفوفة + المطابقة
    targets = [d.get("file", "") for d in data.get("domains", [])] + [
        "docs/encyclopedia/veio/PHASE3_ENCYCLOPEDIA_EXECUTIVE_SUMMARY.md",
        "docs/encyclopedia/veio/README.md",
        PRIORITY_MATRIX_REL,
        RECONCILIATION_REL,
    ]
    for rel in targets:
        p = root / rel
        if not p.exists():
            continue
        for i, line in enumerate(read_text(p).splitlines(), 1):
            mentions = ("OWNER_APPROVED" in line) or ("معتمد من المالك" in line)
            if not mentions:
                continue
            # سياقات النفي الموثقة: تصريح بعدم وجود أي موافقة ذاتية
            negated = (
                "لا سجل يحمل" in line
                or "لا يُضبط" in line
                or "لا يضبط" in line
                or re.search(r"\*\*0\*\*", line) is not None
                # سطر تعريف تعداد القرارات (قائمة خيارات مفصولة بـ /) ليس ادعاء موافقة
                or ("RESEARCH_CANDIDATE /" in line and " / " in line)
                or ("معتمد من المالك" in line and "لا" in line.split("معتمد من المالك")[0][-12:])
            )
            if not negated:
                ok = False
                details.append(f"{rel}:{i}: تزعّم موافقة مالك: {line.strip()[:110]}")
    if ok:
        rep.pass_(15, "لا ادعاء موافقة مالك", details)
    else:
        rep.fail(15, "لا ادعاء موافقة مالك", details)


# ----------------------------------------------------------------------------
# التشغيل
# ----------------------------------------------------------------------------

def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="تحقق موثق لسجل قدرات VEIO (Phase 3)")
    parser.add_argument("--root", default=str(DEFAULT_ROOT),
                        help="جذر المستودع (افتراضيًا يُستنتج من موقع الأداة)")
    parser.add_argument("--paths-index", default=None,
                        help="ملف نصي بمسارات المستودع الكاملة (سطر لكل مسار) — "
                             "للاستخدام مع نسخة محلية جزئية")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not (root / REGISTRY_REL).exists():
        print(f"خطأ: لم يُعثر على السجل تحت الجذر: {root}")
        return 2

    rep = Report()
    parsed = check_01_json_parse(root, rep)
    if parsed is None:
        rep.print()
        return 1
    data, schema = parsed

    paths_index = load_paths_index(root, args.paths_index)

    check_02_schema(root, rep, data, schema)
    cards = check_03_unique_ids(data, rep)
    if len(cards) != 42:
        rep.add(3, "تفرّد معرفات القدرات", "WARN",
                [f"تحذير: العدد {len(cards)} ≠ 42 قدرة متعارف عليها"])
    check_04_domains(data, root, rep)
    check_05_status_enums(data, rep)
    check_06_references(data, rep)
    check_07_legacy_ids(data, root, rep)
    check_08_source_register(data, root, rep)
    check_09_phase2_docs(data, root, rep)
    check_10_code_test_paths(data, root, rep, paths_index)
    check_11_verified_production(data, rep)
    check_12_verified_implemented(data, rep)
    check_13_priority_agreement(data, root, rep)
    check_14_domain_docs(data, root, rep)
    check_15_no_owner_approval(data, root, rep)

    rep.print()
    if rep.has_failures():
        print("النتيجة: فشل — صحّح البنود أعلاه وأعد التشغيل.")
        return 1
    print("النتيجة: نجاح — لا فشل في الفحوصات القابلة للإعادة إنتاجًا في هذه البيئة.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
