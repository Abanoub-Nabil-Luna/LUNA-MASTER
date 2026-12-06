# تقرير نقل دفعة المصادر المتفق عليها — 6 ديسمبر 2026

**المستودع:** `Abanoub-Nabil-Luna/LUNA-MASTER`
**الفرع:** `imports/remaining-agreed-lobsterai-sources-20261206`
**المصدر:** [netease-youdao/LobsterAI](https://github.com/netease-youdao/LobsterAI) — commit `83a7279d04da521d09a43b5119c74dba3659853d`

## نتيجة النقل

تمت إضافة 161 ملفًا جديدًا إلى `third_party/lobsterai/` مع الحفاظ على المسارات الأصلية. فحص شجرة الفرع بعد النقل أكد وجود الملفات الـ161 وعدم وجود أي ملف مفقود أو اختلاف في Git blob SHA-1.

| المجموعة | الملفات المنقولة | الحجم الإجمالي |
|---|---:|---:|
| Desktop Companion (main, renderer, shared, tests) | 133 | 1,199,350 bytes |
| Skill Creator | 18 | 223,954 bytes |
| IMAP/SMTP email | 10 | 89,375 bytes |
| **الإجمالي الجديد** | **161** | **1,512,679 bytes** |

إجمالي مرآة LobsterAI المنتقاة أصبح 470 ملفًا من أصل 4,322 ملفًا upstream. القائمة والبصمات كاملة في `third_party/lobsterai/UPSTREAM_BLOB_MANIFEST.tsv`.

## التراخيص والمصدر

- ملفات LobsterAI العامة تحت MIT، مع الاحتفاظ بملف `third_party/lobsterai/LICENSE` الأصلي.
- `SKILLs/skill-creator` يحمل ترخيص Apache-2.0 مستقلًا؛ نُقل `LICENSE.txt` معه كما هو ولم يُدمج في ترخيص MIT.
- تم تثبيت المصدر على commit محدد، والتحقق بعد النقل من أن SHA لكل ملف في Git tree الخاص بـLUNA يطابق SHA الملف نفسه في شجرة upstream.

## الملفات التي كانت موجودة بالفعل ولم نكررها

- ملفات Office editing وOOXML bridge كانت موجودة بالفعل ضمن الدفعة السابقة ذات 309 ملفات.
- OpenEidon: 1,650 ملفًا مرجعيًا مطابقًا موجودة في `third_party/openeidon/`.
- Hermes Agent وHolix: لقطات المصدر المختارة موجودة مسبقًا تحت `docs/research/imported/` مع ملفات التراخيص وملاحظات المصدر.
- Browser Use وMarkItDown ومصادر أخرى لها ملفات مرجعية محفوظة بالفعل، وبعض الأنماط أعيد تنفيذها في وحدات LUNA الأصلية.

## حدود التفعيل

هذا التغيير **نقل ملفات مصدر** وليس إعلانًا بأن الميزات أصبحت تعمل داخل VEIO:
- Desktop Companion من LobsterAI مبني على Electron/React/TypeScript، ولم يتم ربطه بتطبيق LUNA المبني على Python/PySide6.
- Skill Creator بقي داخل `third_party/`؛ لا تقوم SkillRegistry بتشغيل سكريبتاته ولا إنشاء مهارات تلقائيًا.
- IMAP/SMTP بقي داخل `third_party/`؛ لا يتم تثبيت الاعتماديات أو الوصول إلى البريد أو إرسال رسائل تلقائيًا. يلزم adapter مستقل لإدارة الأسرار وبيانات الدخول وموافقة المستخدم وسجل التدقيق.
- لم يتغير مسار التشغيل أو الصلاحيات أو الاعتماديات الأساسية نتيجة هذا النقل.

## التحقق

- عدد الملفات المضافة: 161 من 161.
- الملفات المفقودة بعد النقل: 0.
- اختلافات Git blob SHA-1 بعد النقل: 0.
- تحديث `IMPORT_NOTES.md` و`UPSTREAM_BLOB_MANIFEST.tsv` وفهرسي `third_party` و`docs/research`.
- لم يتم تشغيل اختبارات Runtime بسبب أن الملفات الجديدة محفوظة كمصدر مرجعي وليست موصولة بالتطبيق. اختبارات upstream المنقولة لا تُحسب اختبارات LUNA.

### جميع المسارات المنقولة

- `third_party/lobsterai/SKILLs/imap-smtp-email/README.md`
- `third_party/lobsterai/SKILLs/imap-smtp-email/SKILL.md`
- `third_party/lobsterai/SKILLs/imap-smtp-email/_meta.json`
- `third_party/lobsterai/SKILLs/imap-smtp-email/package-lock.json`
- `third_party/lobsterai/SKILLs/imap-smtp-email/package.json`
- `third_party/lobsterai/SKILLs/imap-smtp-email/scripts/attachment-storage.js`
- `third_party/lobsterai/SKILLs/imap-smtp-email/scripts/config.js`
- `third_party/lobsterai/SKILLs/imap-smtp-email/scripts/imap.js`
- `third_party/lobsterai/SKILLs/imap-smtp-email/scripts/smtp.js`
- `third_party/lobsterai/SKILLs/imap-smtp-email/setup.sh`
- `third_party/lobsterai/SKILLs/skill-creator/LICENSE.txt`
- `third_party/lobsterai/SKILLs/skill-creator/SKILL.md`
- `third_party/lobsterai/SKILLs/skill-creator/agents/analyzer.md`
- `third_party/lobsterai/SKILLs/skill-creator/agents/comparator.md`
- `third_party/lobsterai/SKILLs/skill-creator/agents/grader.md`
- `third_party/lobsterai/SKILLs/skill-creator/assets/eval_review.html`
- `third_party/lobsterai/SKILLs/skill-creator/eval-viewer/generate_review.py`
- `third_party/lobsterai/SKILLs/skill-creator/eval-viewer/viewer.html`
- `third_party/lobsterai/SKILLs/skill-creator/references/schemas.md`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/__init__.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/aggregate_benchmark.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/generate_report.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/improve_description.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/package_skill.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/quick_validate.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/run_eval.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/run_loop.py`
- `third_party/lobsterai/SKILLs/skill-creator/scripts/utils.py`
- `third_party/lobsterai/src/main/desktopCompanion/companionAnalytics.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionAnalytics.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionClipboard.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionClipboard.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionContextInspector.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionContextInspector.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionContextMenu.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionLauncher.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionLauncher.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionLogin.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionLogin.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionPermissionGuide.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionPermissionGuide.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionResults.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionScreenshot.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionScreenshot.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionSelection.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionSelection.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionStage.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionWindow.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/companionWindow.ts`
- `third_party/lobsterai/src/main/desktopCompanion/desktopCompanionManager.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/desktopCompanionManager.ts`
- `third_party/lobsterai/src/main/desktopCompanion/fileDragMonitor.ts`
- `third_party/lobsterai/src/main/desktopCompanion/fileDragProximity.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/fileDragProximity.ts`
- `third_party/lobsterai/src/main/desktopCompanion/foregroundAppMonitor.ts`
- `third_party/lobsterai/src/main/desktopCompanion/languageToolClient.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/languageToolClient.ts`
- `third_party/lobsterai/src/main/desktopCompanion/languageToolsController.ts`
- `third_party/lobsterai/src/main/desktopCompanion/languageToolsPreload.ts`
- `third_party/lobsterai/src/main/desktopCompanion/quickAnswerProxy.e2e.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/quickAnswerService.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/quickAnswerService.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionApps.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionApps.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionGesture.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionGesture.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionKeys.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionKeys.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionMiss.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/selectionMiss.ts`
- `third_party/lobsterai/src/main/desktopCompanion/systemMonitors.test.ts`
- `third_party/lobsterai/src/main/desktopCompanion/windowsNative.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionComposer.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionContextBar.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionContextMenu.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionMarkdown.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionOrb.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionResultSurface.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionScreenshot.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionStage.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/CompanionTaskFollowUp.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/DesktopCompanionSettings.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/LanguageToolsSurface.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/LanguageToolsSurface.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/PermissionGuideSurface.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/SelectionCard.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/SelectionLoginRequired.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/SelectionSurface.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/SelectionTaskContextCard.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/SelectionToolbarSettings.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/analytics.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/analytics.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionComposerBootstrap.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionComposerBootstrap.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionFollowUp.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionFollowUp.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionPresentation.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionPresentation.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionResult.css`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionTasks.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/companionTheme.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/desktopCompanion.css`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/languageTools.css`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/mascot/CompanionCharacter.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/mascot/LobsterMark.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/mascot/PetAtlasPlayer.tsx`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/mascot/companionMood.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/mascot/companionMood.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/permissionGuide.css`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/selectionSurface.css`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/selectionToolbarPresentation.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/shortcut.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/speechQueue.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/speechQueue.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useCompanionAuth.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useCompanionFollowUp.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useCompanionRecentTasks.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useCompanionSession.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useComposerMotion.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useComposerMotion.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useDesktopCompanionState.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useLanguageTools.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useMeasuredSurface.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/usePointerPassThrough.test.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/usePointerPassThrough.ts`
- `third_party/lobsterai/src/renderer/components/desktopCompanion/useTranslationFollowUp.ts`
- `third_party/lobsterai/src/renderer/desktopCompanion.tsx`
- `third_party/lobsterai/src/shared/desktopCompanion/analytics.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/analytics.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/appCategories.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/appCategories.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/constants.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/contextActions.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/contextActions.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/contextMenu.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/contextMenu.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/copy.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/fileKinds.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/fileKinds.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/geometry.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/geometry.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/languageTools.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/languageToolsCopy.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/launcher.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/launcher.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/permissionGuide.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/permissionGuide.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/petAtlas.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/petAtlas.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/results.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/results.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/screenshot.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/screenshot.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/selectionActions.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/selectionActions.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/selectionApps.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/selectionTaskContext.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/selectionTaskContext.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/selectionToolbar.test.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/selectionToolbar.ts`
- `third_party/lobsterai/src/shared/desktopCompanion/skins.ts`
