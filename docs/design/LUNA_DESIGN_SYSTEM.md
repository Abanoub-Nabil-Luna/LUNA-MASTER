# نظام تصميم LUNA

الكود: `modules/ui/luna_design/` — طبقة بايثون نقية (قابلة للاختبار بلا Qt) + طبقة Qt للمكونات.

| الملف | المسؤولية |
|---|---|
| `tokens.py` | المسافات (شبكة 4px)، الزوايا، سلم الخطوط، الارتفاعات (ظلال)، الحركة |
| `colors.py` | mix / rgba / نسبة التباين WCAG |
| `themes.py` | ألوان أساسية لكل ثيم + اشتقاق الزجاج والخطوط والظلال والخلفية المحيطية |
| `qss.py` | أقسام الأنماط (base, inputs, buttons, collections, shell, chat, dashboard, workspace) |
| `runtime.py` | الثيم الفعّال `set_theme()` |
| `components.py` | `build_page`, `build_card`, `elevate`, `StatusPill`, `EmptyState`, `fade_in` |

## قواعد
- لا ألوان حرفية في قوالب QSS ولا في `setStyleSheet` داخل `main.py`؛ كل شيء عبر `@token@` أو objectName/property.
- ثيم جديد = إضافة قاموس ~12 سطراً في `themes.py`.
- الشفافية: `GLASS_LEVELS` (low / medium / high)، الافتراضي Medium.
- الأزرار: `role` = primary / ghost / danger. الحالات: `property("active")`, `property("state")`.
- الحركة: ≤ 260ms، وتُعطَّل بـ `LUNA_REDUCE_MOTION=1`.
- أيقونات الاختيار والأسهم ومقابض المفاتيح: `assets/ui/*.png` تُولَّد بـ `tools/design/generate_ui_assets.py`.

## لقطات الشاشة
```
set LUNA_SCREENSHOT_DIR=design_shots
python main.py
```
تُحفظ لقطة لكل صفحة ولكل ثيم ثم يُغلق التطبيق.
