# الدفعة 2 — خطوات الربط في main.py (المزودون + التحكم + الواجهة)

الوحدات الجديدة مكتملة ومختبرة، لكن الربط الحي يتم في main.py (ملف 491KB)
في نقاط محددة. هذه هي الأسطر بالظبط:

## 1) زر Team — بعد إنشاء AGENT_ORCHESTRATOR (حول السطر 790)

\`\`\`python
from luna_team_runtime import configure as _configure_team_runtime
TEAM_RUNTIME = _configure_team_runtime(
    orchestrator=AGENT_ORCHESTRATOR, router=MODEL_ROUTER,
    allow_cloud_fn=_luna_allow_cloud, memory=MEMORY_PLUS)
\`\`\`

## 2) زرا Memory وTeam — في كتلة الواجهة بعد صندوق الكتابة

\`\`\`python
from composer_chip_state import ComposerChipState
from composer_chips import (build_composer_chips, build_memory_panel,
                            build_team_panel, update_memory_panel,
                            update_team_panel)
from luna_multi_provider_team import MultiProviderTeam

_COMPOSER_STATE = ComposerChipState(memory_default=PARTIAL_FEATURES.state.get('memory_default', True))
composer_chips_bar = build_composer_chips(
    state=_COMPOSER_STATE,
    on_memory_toggled=lambda checked: PARTIAL_FEATURES.set('memory_default', bool(checked)))
_composer_layout.addWidget(composer_chips_bar)  # تخطيط صندوق الكتابة الحالي

memory_panel = build_memory_panel()
team_panel = build_team_panel()
MULTI_PROVIDER_TEAM = MultiProviderTeam(MODEL_ROUTER, allow_cloud_fn=_luna_allow_cloud)

def _refresh_memory_panel_for_message(message_text):
    retrieved = []  # من MEMORY_PLUS.context_block(message, limit=3) عند توفر سرد مصادره
    update_memory_panel(memory_panel, _COMPOSER_STATE.build_memory_payload(retrieved))

def _refresh_team_panel():
    runtime = TEAM_RUNTIME
    if runtime is not None and runtime.active_teams():
        update_team_panel(team_panel, runtime.status(runtime.active_teams()[0]['id']))
        update_team_providers(team_panel, MULTI_PROVIDER_TEAM.availability())
\`\`\`

عند الإرسال: \`_COMPOSER_STATE.after_send()\` ثم إن كان \`team_enabled\`
فعّل مسار الفريق لهذه الرسالة فقط:

\`\`\`python
if _COMPOSER_STATE.for_message()['team'] and TEAM_RUNTIME is not None:
    created = TEAM_RUNTIME.create_from_goal(user_message)
    TEAM_RUNTIME.run_background(created['id'])
\`\`\`

## 3) Multi-Provider — توزيع المزودين (متغير بيئة، بلا configure عالمي)

\`\`\`bat
set LOKY_TASK_PROVIDER_MAP={"team_researcher":"gemini","team_analyst":"groq","team_web":"deepseek","team_synthesis":"gemini"}
\`\`\`

بدون هذه الخريطة يعمل الوضع بصدق \`single_path\` على المزود الأساسي — لا
ادعاء توزيع وهمي. وضبط الخصوصية المحلي يُلغي كل المسارات السحابية تلقائيًا.

## 4) Computer Control الموحد — بجانب أدوات التحكم الحالية

\`\`\`python
from computer_control_facade import ComputerControlFacade
COMPUTER_CONTROL = ComputerControlFacade()

# في أدوات الوكيل: أي إجراء إدخال جديد يمر عبر:
report = COMPUTER_CONTROL.execute(
    {'kind': 'type', 'window': 'المفكرة', 'steps': [...], 'text': '...'},
    owner='computer-agent', verify=lambda r: <فحص الشاشة/العنصر بعد الإجراء>)
\`\`\`

القفل \`COMPUTER_CONTROL.lock\` هو قفل الإدخال المشترك لكل الوكلاء؛
إجراءات القراءة لا تحجزه. المحركات الحالية تبقى بصلاحياتها (UIA gate و
computer_control permission) بلا تجاوز.

## 5) صفحة Projects — في كتلة القائمة الجانبية

\`\`\`python
from projects_page import ProjectsPageController, build_projects_panel, refresh_projects_panel
PROJECTS_CONTROLLER = ProjectsPageController(PROJECT_STORE)  # المتغير الحالي لـProjectWorkspaceStore في main
projects_panel = build_projects_panel()
refresh_projects_panel(projects_panel, PROJECTS_CONTROLLER)
\`\`\`

## تشغيل الاختبارات على Windows

\`\`\`bat
python -m pytest tests/test_luna_team_runtime.py tests/test_multi_provider_team.py tests/test_computer_control_facade.py tests/test_composer_chips.py tests/test_projects_page.py -v
\`\`\`
