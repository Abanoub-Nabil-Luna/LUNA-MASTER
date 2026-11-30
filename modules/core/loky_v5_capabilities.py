"""LOKY V5 capability catalog for the full 100-capability roadmap."""
from __future__ import annotations
import json, re
from pathlib import Path
from typing import Any

class LOKYV5CapabilityRegistry:
    def __init__(self, project_dir: str | Path):
        self.project_dir = Path(project_dir).resolve()
        self.path = self.project_dir / 'data' / 'catalogs' / 'LOKY_V5_CAPABILITIES_100.json'
        # Backward compatibility for older project folders that still keep the catalog in the root.
        legacy_path = self.project_dir / 'LOKY_V5_CAPABILITIES_100.json'
        if not self.path.is_file() and legacy_path.is_file():
            self.path = legacy_path
        self.data: dict[str, Any] = {}
        self.capabilities: list[dict[str, Any]] = []
        self.reload()

    def reload(self) -> None:
        data = json.loads(self.path.read_text(encoding='utf-8'))
        rows = data.get('capabilities')
        if not isinstance(rows, list) or len(rows) != 100:
            raise ValueError('سجل LOKY V5 يجب أن يحتوي على 100 قدرة بالضبط.')
        numbers = [int(row.get('number', -1)) for row in rows]
        if numbers != list(range(1, 101)):
            raise ValueError('أرقام القدرات يجب أن تكون متتابعة من 1 إلى 100.')
        if len({str(row.get('id', '')) for row in rows}) != 100:
            raise ValueError('معرفات القدرات مكررة.')
        for row in rows:
            if not row.get('name_ar') or not row.get('core_systems'):
                raise ValueError('كل قدرة يجب أن تحتوي اسمًا عربيًا ونظامًا مرتبطًا واحدًا على الأقل.')
        self.data, self.capabilities = data, rows

    def get(self, number: int):
        return next((row for row in self.capabilities if row['number'] == number), None)

    def handle_command(self, message: str) -> str | None:
        text = str(message or '').strip()
        if re.fullmatch(r'(?:اعرض|اظهر|أظهر) قدرات LOKY(?: V5)?(?: الـ?(?:80|100))?', text, re.I):
            lines = ['قدرات LOKY V5 — 100 قدرة بالأرقام الأصلية:']
            current = None
            for row in self.capabilities:
                if row['group'] != current:
                    current = row['group']; lines.append('\n' + current + ':')
                lines.append(f"{row['number']}. {row['name_ar']} ({row['name_en']})")
            lines.append('\nتنبيه: التسجيل لا يعني أن كل قدرة متصلة ومختبرة تشغيليًا.')
            return '\n'.join(lines)
        match = re.fullmatch(r'(?:حالة القدرة|تفاصيل القدرة)\s*[:：]?\s*(\d{1,3})', text)
        if match:
            row = self.get(int(match.group(1)))
            if not row: return 'رقم القدرة غير موجود. الأرقام المتاحة من 1 إلى 100.'
            return (f"القدرة {row['number']}: {row['name_ar']} ({row['name_en']})\n"
                    f"المجموعة: {row['group']}\nالوصف: {row['description_ar']}\n"
                    f"الأنظمة المرتبطة: {', '.join(row['core_systems'])}\n"
                    f"الحالة: {row.get('status_ar', 'تحتاج تدقيقًا تشغيليًا')}\n"
                    'ملاحظة: لا تُعد مكتملة قبل اختبارها فعليًا.')
        if text in ('حالة قدرات LOKY','حالة قدرات LOKY V5','ملخص قدرات LOKY'):
            groups={}
            for row in self.capabilities: groups[row['group']]=groups.get(row['group'],0)+1
            return 'إجمالي القدرات المسجلة: 100.\n'+'\n'.join(f'- {k}: {v}' for k,v in groups.items())+'\nالتوصيل والاختبار الفعلي لكل قدرة يُسجلان منفصلين.'
        return None
